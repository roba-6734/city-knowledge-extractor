from __future__ import annotations

from pathlib import Path

CONTROLLED_PREDICATES = {
    "opening days": "opening_days",
    "opening_hours": "opening_hours",
    "opening hours": "opening_hours",
    "hours": "opening_hours",
    "location": "location",
    "address": "location",
    "contact": "contact_info",
    "contact email": "contact_email",
    "email": "contact_email",
    "contact phone": "contact_phone",
    "phone": "contact_phone",
    "website": "website",
    "building_name": "building_name",
}

ALLOWED_PREFIXES = {
    "building_name",
    "location",
    "opening_days",
    "opening_hours",
    "contact_info",
    "contact_email",
    "contact_phone",
    "website",
    "ticket_info",
    "accessibility",
    "architect",
    "established_year",
}

LOG_PATH = Path(__file__).resolve().parents[2] / "data" / "validation.log"


def canonicalize_predicate(raw: str) -> str:
    normalized = raw.strip().lower().replace("-", " ")
    if normalized in CONTROLLED_PREDICATES:
        return CONTROLLED_PREDICATES[normalized]
    underscored = normalized.replace(" ", "_")
    return underscored


def validate_triples(triples: list[dict]) -> tuple[list[dict], list[str]]:
    warnings: list[str] = []
    cleaned: list[dict] = []

    for index, item in enumerate(triples, start=1):
        entity = str(item.get("entity", "")).strip()
        predicate = canonicalize_predicate(str(item.get("predicate", "")).strip())
        value_raw = item.get("value")
        value = "" if value_raw is None else str(value_raw).strip()
        confidence = item.get("confidence")
        confidence = float(confidence) if confidence is not None else None

        if not entity:
            warnings.append(f"Row {index}: empty entity dropped")
            continue
        if not predicate:
            warnings.append(f"Row {index}: empty predicate dropped")
            continue
        if predicate not in ALLOWED_PREFIXES:
            warnings.append(f"Row {index}: non-controlled predicate '{predicate}'")
        if not value:
            warnings.append(f"Row {index}: empty value for predicate '{predicate}'")

        needs_review = (confidence is not None and confidence < 0.6) or not value
        if needs_review:
            warnings.append(f"Row {index}: marked for review (low confidence/incomplete)")

        cleaned.append(
            {
                "entity": entity,
                "predicate": predicate,
                "value": value or "UNKNOWN",
                "confidence": confidence,
                "needs_review": needs_review,
            }
        )

    if warnings:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write("\n".join(warnings) + "\n")

    return cleaned, warnings