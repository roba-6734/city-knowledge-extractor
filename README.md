# City Information Knowledge Extractor (MVP)

Modular MVP pipeline for extracting urban knowledge graph facts from a single public building website.

## What is implemented

- HTML scraping and ingestion (text + tables via BeautifulSoup)
- Boilerplate cleanup (header/footer/nav/script/style removal)
- Raw scrape JSON artifact storage in `data/raw_<doc_id>.json`
- LLM extraction to RDF-style triples (`entity`, `predicate`, `value`)
- Prompt template enforcing strict JSON output and uncertainty handling
- Triple normalization + validation with controlled vocabulary and warning logs
- FastAPI backend for scrape, extract, retrieve, and human correction endpoints
- Minimal human-in-the-loop web UI for editing and submitting triples
- SQLite persistence (`data/citykg.db`)

## Project structure

- `app/services/scraper.py`: scraping + text/table extraction
- `app/services/prompts.py`: LLM prompt templates
- `app/services/llm_extractor.py`: Chat Completions call + safe JSON parsing
- `app/services/validator.py`: predicate normalization, validation, low-confidence flags
- `app/core/db.py`: SQLite schema + persistence helpers
- `app/main.py`: FastAPI app + API routes + UI route
- `app/templates/index.html`, `app/static/*`: review UI
- `scripts/run_pipeline.py`: CLI demo runner
- `data/example_triples_louvre_abu_dhabi.json`: example extracted triples artifact

## Setup

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

Set API key:

```bash
set OPENAI_API_KEY=your_key_here
```

## Run backend

```bash
uvicorn app.main:app --reload
```

Open:

- `http://127.0.0.1:8000/` for web interface
- `http://127.0.0.1:8000/docs` for API docs

## End-to-end flow

1. Enter building URL and click `1. Scrape`
2. Click `2. Extract Triples` (calls LLM)
3. Edit triples in table (human correction)
4. Click `3. Submit Corrections`

## API summary

- `POST /api/scrape` body: `{ "url": "https://..." }`
- `POST /api/extract/{doc_id}` body: `{ "model": "gpt-4o-mini" }`
- `GET /api/triples/{doc_id}`
- `POST /api/triples/{doc_id}/submit` body: `{ "triples": [...] }`

## Design notes

- `needs_review=true` is assigned for low-confidence (<0.6) or incomplete values.
- Controlled predicates are canonicalized (e.g., `opening hours` -> `opening_hours`).
- Validation warnings are appended to `data/validation.log`.
- MVP assumes one building website per run/document.# -city-knowledge-extractor
