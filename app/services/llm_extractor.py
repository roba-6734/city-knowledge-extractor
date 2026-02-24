from __future__ import annotations

import json
import os
from typing import Any

import requests

from app.services.prompts import SYSTEM_PROMPT, build_user_prompt


class LLMExtractionError(RuntimeError):
    pass


def _extract_json_blob(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:].strip()

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or start >= end:
        raise LLMExtractionError("LLM response did not contain JSON")

    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise LLMExtractionError(f"Invalid JSON from LLM: {exc}") from exc


def call_chat_llm(url: str, text: str, tables: list[dict], model: str) -> dict[str, Any]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise LLMExtractionError("Missing OPENAI_API_KEY")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(url=url, text=text, tables=tables)},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }

    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
        timeout=60,
    )
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]["content"]
    return _extract_json_blob(message)


def to_triple_list(extracted: dict[str, Any]) -> list[dict[str, Any]]:
    facts = extracted.get("facts", [])
    triples: list[dict[str, Any]] = []
    for fact in facts:
        triples.append(
            {
                "entity": str(fact.get("entity", "")).strip(),
                "predicate": str(fact.get("predicate", "")).strip(),
                "value": fact.get("value"),
                "confidence": fact.get("confidence"),
                "evidence": str(fact.get("evidence", "")).strip(),
            }
        )
    return triples