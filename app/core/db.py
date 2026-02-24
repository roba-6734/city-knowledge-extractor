from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "citykg.db"


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                status TEXT NOT NULL,
                raw_json_path TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS triples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id INTEGER NOT NULL,
                entity TEXT NOT NULL,
                predicate TEXT NOT NULL,
                value TEXT NOT NULL,
                confidence REAL,
                source TEXT NOT NULL,
                needs_review INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (doc_id) REFERENCES documents(id)
            );
            """
        )
        conn.commit()


@contextmanager
def get_conn() -> Iterable[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_document(url: str, status: str = "scraped", raw_json_path: str | None = None) -> int:
    now = utcnow_iso()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO documents (url, status, raw_json_path, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (url, status, raw_json_path, now, now),
        )
        return int(cur.lastrowid)


def update_document(doc_id: int, **fields: object) -> None:
    if not fields:
        return
    fields["updated_at"] = utcnow_iso()
    columns = ", ".join(f"{key} = ?" for key in fields)
    values = list(fields.values()) + [doc_id]
    with get_conn() as conn:
        conn.execute(f"UPDATE documents SET {columns} WHERE id = ?", values)


def get_document(doc_id: int) -> sqlite3.Row | None:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()


def list_documents() -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM documents ORDER BY id DESC").fetchall()


def save_raw_json(doc_id: int, payload: dict) -> str:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / f"raw_{doc_id}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")
    return str(path)


def load_raw_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def replace_triples(doc_id: int, triples: list[dict], source: str) -> None:
    now = utcnow_iso()
    with get_conn() as conn:
        conn.execute("DELETE FROM triples WHERE doc_id = ?", (doc_id,))
        conn.executemany(
            """
            INSERT INTO triples (doc_id, entity, predicate, value, confidence, source, needs_review, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    doc_id,
                    item["entity"],
                    item["predicate"],
                    item["value"],
                    item.get("confidence"),
                    source,
                    1 if item.get("needs_review", False) else 0,
                    now,
                )
                for item in triples
            ],
        )


def get_triples(doc_id: int) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM triples WHERE doc_id = ? ORDER BY id", (doc_id,)).fetchall()