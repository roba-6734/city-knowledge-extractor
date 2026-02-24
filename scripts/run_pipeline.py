from __future__ import annotations

import argparse
import json

from app.core import db
from app.services.llm_extractor import call_chat_llm, to_triple_list
from app.services.scraper import scrape_url
from app.services.validator import validate_triples


def run(url: str, model: str) -> None:
    db.init_db()

    scraped = scrape_url(url)
    doc_id = db.create_document(url=url, status="scraped")
    raw_path = db.save_raw_json(doc_id, scraped)
    db.update_document(doc_id, raw_json_path=raw_path)

    extracted = call_chat_llm(url=url, text=scraped["text"], tables=scraped["tables"], model=model)
    triples = to_triple_list(extracted)
    normalized, warnings = validate_triples(triples)
    db.replace_triples(doc_id, normalized, source="llm")
    db.update_document(doc_id, status="extracted")

    print(f"doc_id={doc_id}")
    print("warnings:")
    for warning in warnings:
        print(" -", warning)

    print("triples:")
    print(json.dumps(normalized, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run city KG extraction pipeline on one URL.")
    parser.add_argument("url", help="Public building website URL")
    parser.add_argument("--model", default="gpt-4o-mini")
    args = parser.parse_args()
    run(args.url, args.model)