from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.db.database import db_session


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_conversation(
    title: str,
    input_lang: str,
    output_lang: str,
    domain: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    conv_id = str(uuid.uuid4())
    now = utc_now_iso()
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO conversations (id, title, input_lang, output_lang, domain, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (conv_id, title, input_lang, output_lang, domain, now, now),
        )
    return {
        "id": conv_id,
        "title": title,
        "input_lang": input_lang,
        "output_lang": output_lang,
        "domain": domain,
        "created_at": now,
        "updated_at": now,
    }


def list_conversations(limit: int = 30, db_path: Path | None = None) -> list[dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_conversation_messages(conversation_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conversation_id,),
        ).fetchall()
    results = []
    for r in rows:
        item = dict(r)
        item["citations"] = json.loads(item.pop("citations_json", "[]") or "[]")
        raw_alert = item.pop("safety_alert_json", None)
        item["safety_alert"] = json.loads(raw_alert) if raw_alert else None
        results.append(item)
    return results


def add_message(
    conversation_id: str,
    role: str,
    content: str,
    input_mode: str = "text",
    input_lang: str = "hi",
    output_lang: str = "hi",
    transcript_confidence: float | None = None,
    citations: list[dict[str, Any]] | None = None,
    safety_alert: dict[str, Any] | None = None,
    audio_url: str | None = None,
    engine_mode: str = "llm",
    db_path: Path | None = None,
) -> dict[str, Any]:
    msg_id = str(uuid.uuid4())
    now = utc_now_iso()
    citations_json = json.dumps(citations or [], ensure_ascii=False)
    safety_json = json.dumps(safety_alert, ensure_ascii=False) if safety_alert else None
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO messages (
                id, conversation_id, role, input_mode, input_lang, output_lang,
                content, transcript_confidence, citations_json, safety_alert_json,
                audio_url, engine_mode, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                msg_id,
                conversation_id,
                role,
                input_mode,
                input_lang,
                output_lang,
                content,
                transcript_confidence,
                citations_json,
                safety_json,
                audio_url,
                engine_mode,
                now,
            ),
        )
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
    return {
        "id": msg_id,
        "conversation_id": conversation_id,
        "role": role,
        "input_mode": input_mode,
        "input_lang": input_lang,
        "output_lang": output_lang,
        "content": content,
        "transcript_confidence": transcript_confidence,
        "citations": citations or [],
        "safety_alert": safety_alert,
        "audio_url": audio_url,
        "engine_mode": engine_mode,
        "created_at": now,
    }


def upsert_kb_document(
    doc_key: str,
    domain: str,
    language: str,
    title: str,
    source_name: str,
    version: str,
    content_hash: str,
    chunks: list[dict[str, Any]],
    db_path: Path | None = None,
) -> bool:
    now = utc_now_iso()
    with db_session(db_path) as conn:
        existing = conn.execute(
            "SELECT id, content_hash FROM kb_documents WHERE doc_key = ?",
            (doc_key,),
        ).fetchone()
        if existing and existing["content_hash"] == content_hash:
            return False

        if existing:
            doc_id = existing["id"]
            conn.execute("DELETE FROM kb_chunks WHERE doc_id = ?", (doc_id,))
            conn.execute(
                """
                UPDATE kb_documents
                SET domain = ?, language = ?, title = ?, source_name = ?,
                    version = ?, content_hash = ?, updated_at = ?
                WHERE id = ?
                """,
                (domain, language, title, source_name, version, content_hash, now, doc_id),
            )
        else:
            cur = conn.execute(
                """
                INSERT INTO kb_documents (doc_key, domain, language, title, source_name, version, content_hash, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (doc_key, domain, language, title, source_name, version, content_hash, now),
            )
            doc_id = cur.lastrowid

        for idx, chunk in enumerate(chunks):
            emb = json.dumps(chunk["embedding"]) if chunk.get("embedding") else None
            conn.execute(
                """
                INSERT INTO kb_chunks (doc_id, domain, language, title, source_name, chunk_index, chunk_text, keywords, embedding_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc_id,
                    domain,
                    language,
                    title,
                    source_name,
                    idx,
                    chunk["text"],
                    chunk.get("keywords", ""),
                    emb,
                ),
            )
    return True


def list_kb_stats(db_path: Path | None = None) -> dict[str, Any]:
    with db_session(db_path) as conn:
        docs = conn.execute(
            "SELECT domain, language, COUNT(*) as doc_count FROM kb_documents GROUP BY domain, language"
        ).fetchall()
        total_chunks = conn.execute("SELECT COUNT(*) as cnt FROM kb_chunks").fetchone()["cnt"]
    return {
        "total_chunks": total_chunks,
        "breakdown": [dict(r) for r in docs],
    }


def enqueue_sync_event(
    event_type: str,
    payload: dict[str, Any],
    idempotency_key: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    idem = idempotency_key or str(uuid.uuid4())
    now = utc_now_iso()
    payload_json = json.dumps(payload, ensure_ascii=False)
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO sync_outbox (event_type, payload_json, idempotency_key, status, created_at)
            VALUES (?, ?, ?, 'pending', ?)
            """,
            (event_type, payload_json, idem, now),
        )
        row = conn.execute(
            "SELECT * FROM sync_outbox WHERE idempotency_key = ?",
            (idem,),
        ).fetchone()
    return dict(row)


def get_pending_outbox(limit: int = 20, db_path: Path | None = None) -> list[dict[str, Any]]:
    now = utc_now_iso()
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM sync_outbox
            WHERE status IN ('pending', 'failed')
              AND (next_retry_at IS NULL OR next_retry_at <= ?)
            ORDER BY created_at ASC
            LIMIT ?
            """,
            (now, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def mark_outbox_synced(ids: list[int], db_path: Path | None = None) -> None:
    if not ids:
        return
    now = utc_now_iso()
    placeholders = ",".join("?" for _ in ids)
    with db_session(db_path) as conn:
        conn.execute(
            f"UPDATE sync_outbox SET status = 'synced', synced_at = ?, last_error = NULL WHERE id IN ({placeholders})",
            [now, *ids],
        )


def mark_outbox_failed(item_id: int, error: str, retry_count: int, db_path: Path | None = None) -> None:
    backoff_seconds = min(3600, 30 * (2**retry_count))
    next_retry = (datetime.now(timezone.utc) + timedelta(seconds=backoff_seconds)).isoformat()
    with db_session(db_path) as conn:
        conn.execute(
            """
            UPDATE sync_outbox
            SET status = 'failed', retry_count = ?, last_error = ?, next_retry_at = ?
            WHERE id = ?
            """,
            (retry_count + 1, error[:300], next_retry, item_id),
        )


def list_outbox_items(limit: int = 50, db_path: Path | None = None) -> dict[str, Any]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM sync_outbox ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        counts = conn.execute(
            "SELECT status, COUNT(*) as cnt FROM sync_outbox GROUP BY status"
        ).fetchall()
    summary = {r["status"]: r["cnt"] for r in counts}
    return {
        "counts": summary,
        "pending_total": summary.get("pending", 0) + summary.get("failed", 0),
        "items": [dict(r) for r in rows],
    }


def get_sync_state(key: str, default: str = "", db_path: Path | None = None) -> str:
    with db_session(db_path) as conn:
        row = conn.execute("SELECT value FROM sync_state WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_sync_state(key: str, value: str, db_path: Path | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "INSERT INTO sync_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
