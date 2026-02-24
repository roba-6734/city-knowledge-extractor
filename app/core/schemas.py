from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, HttpUrl


class ScrapeRequest(BaseModel):
    url: HttpUrl


class ScrapeResponse(BaseModel):
    doc_id: int
    url: str
    text_preview: str
    tables_found: int


class ExtractionRequest(BaseModel):
    model: str = "gpt-4o-mini"


class TripleIn(BaseModel):
    entity: str = Field(..., min_length=1)
    predicate: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)
    confidence: Optional[float] = None
    source: str = "llm"
    needs_review: bool = False


class TripleRecord(TripleIn):
    id: int
    doc_id: int


class ExtractionResponse(BaseModel):
    doc_id: int
    triples: List[TripleRecord]
    warnings: List[str]


class CorrectionPayload(BaseModel):
    triples: List[TripleIn]


class DocSummary(BaseModel):
    id: int
    url: str
    status: str
    created_at: str