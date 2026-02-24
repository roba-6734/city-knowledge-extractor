from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.core import db
from app.core.schemas import (
    CorrectionPayload,
    DocSummary,
    ExtractionRequest,
    ExtractionResponse,
    ScrapeRequest,
    ScrapeResponse,
    TripleRecord,
)
from app.services.llm_extractor import LLMExtractionError, call_chat_llm, to_triple_list
from app.services.scraper import scrape_url
from app.services.validator import validate_triples

app = FastAPI(title="City Information Knowledge Extractor", version="0.1.0")

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.on_event("startup")
def startup() -> None:
    db.init_db()


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/docs", response_model=list[DocSummary])
def list_docs() -> list[DocSummary]:
    rows = db.list_documents()
    return [
        DocSummary(id=row["id"], url=row["url"], status=row["status"], created_at=row["created_at"])
        for row in rows
    ]


@app.post("/api/scrape", response_model=ScrapeResponse)
def scrape_endpoint(payload: ScrapeRequest) -> ScrapeResponse:
    scraped = scrape_url(str(payload.url))
    doc_id = db.create_document(url=str(payload.url), status="scraped")
    raw_path = db.save_raw_json(doc_id, scraped)
    db.update_document(doc_id, raw_json_path=raw_path)

    preview = scraped["text"][:220] + ("..." if len(scraped["text"]) > 220 else "")
    return ScrapeResponse(
        doc_id=doc_id,
        url=scraped["url"],
        text_preview=preview,
        tables_found=len(scraped["tables"]),
    )


@app.post("/api/extract/{doc_id}", response_model=ExtractionResponse)
def extract_endpoint(doc_id: int, payload: ExtractionRequest) -> ExtractionResponse:
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if not doc["raw_json_path"]:
        raise HTTPException(status_code=400, detail="No raw scrape JSON found")

    raw = db.load_raw_json(doc["raw_json_path"])
    try:
        extracted = call_chat_llm(
            url=doc["url"],
            text=raw.get("text", ""),
            tables=raw.get("tables", []),
            model=payload.model,
        )
    except LLMExtractionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {exc}") from exc

    triples = to_triple_list(extracted)
    normalized, warnings = validate_triples(triples)
    db.replace_triples(doc_id, normalized, source="llm")
    db.update_document(doc_id, status="extracted")

    rows = db.get_triples(doc_id)
    return ExtractionResponse(
        doc_id=doc_id,
        warnings=warnings,
        triples=[
            TripleRecord(
                id=row["id"],
                doc_id=row["doc_id"],
                entity=row["entity"],
                predicate=row["predicate"],
                value=row["value"],
                confidence=row["confidence"],
                source=row["source"],
                needs_review=bool(row["needs_review"]),
            )
            for row in rows
        ],
    )


@app.get("/api/triples/{doc_id}", response_model=list[TripleRecord])
def get_triples(doc_id: int) -> list[TripleRecord]:
    if not db.get_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    rows = db.get_triples(doc_id)
    return [
        TripleRecord(
            id=row["id"],
            doc_id=row["doc_id"],
            entity=row["entity"],
            predicate=row["predicate"],
            value=row["value"],
            confidence=row["confidence"],
            source=row["source"],
            needs_review=bool(row["needs_review"]),
        )
        for row in rows
    ]


@app.post("/api/triples/{doc_id}/submit", response_model=list[TripleRecord])
def submit_corrections(doc_id: int, payload: CorrectionPayload) -> list[TripleRecord]:
    if not db.get_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found")

    normalized, _warnings = validate_triples([item.model_dump() for item in payload.triples])
    db.replace_triples(doc_id, normalized, source="human")
    db.update_document(doc_id, status="reviewed")

    rows = db.get_triples(doc_id)
    return [
        TripleRecord(
            id=row["id"],
            doc_id=row["doc_id"],
            entity=row["entity"],
            predicate=row["predicate"],
            value=row["value"],
            confidence=row["confidence"],
            source=row["source"],
            needs_review=bool(row["needs_review"]),
        )
        for row in rows
    ]