from __future__ import annotations

SYSTEM_PROMPT = """
You extract urban knowledge graph facts from scraped building website text.
Return ONLY strict JSON.
If a value is missing or uncertain, set value to null and confidence below 0.5.
Use short predicates from this vocabulary when possible:
- building_name
- location
- opening_days
- opening_hours
- contact_email
- contact_phone
- website
- ticket_info
- accessibility
- architect
- established_year
""".strip()


def build_user_prompt(url: str, text: str, tables: list[dict]) -> str:
    table_snippet = tables[:3]
    return f"""
URL: {url}

TEXT (possibly noisy):
{text[:9000]}

TABLES:
{table_snippet}

Produce JSON in this schema:
{{
  "building_entity": "string",
  "facts": [
    {{
      "entity": "string",
      "predicate": "string",
      "value": "string or null",
      "confidence": 0.0,
      "evidence": "short quote"
    }}
  ],
  "notes": ["string"]
}}

Rules:
- facts must be RDF-style triples represented as entity/predicate/value.
- no markdown, no explanation outside JSON.
- include uncertain facts with low confidence rather than hallucinating certainty.
""".strip()