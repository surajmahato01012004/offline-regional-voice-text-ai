from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from app.config import settings
from app.db.repositories import (
    get_pending_outbox,
    get_sync_state,
    mark_outbox_failed,
    mark_outbox_synced,
    set_sync_state,
    utc_now_iso,
)
from app.services.rag_service import ingest_kb_records


async def check_sync_connectivity() -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(f"{settings.sync_server_url}/health")
            resp.raise_for_status()
            return {"online": True, "server_url": settings.sync_server_url}
    except Exception as exc:
        return {"online": False, "server_url": settings.sync_server_url, "reason": str(exc)}


async def run_sync_once(db_path: Path | None = None) -> dict[str, Any]:
    connectivity = await check_sync_connectivity()
    if not connectivity["online"]:
        return {
            "status": "offline",
            "synced_events": 0,
            "kb_updated": 0,
            "message": "No sync server reachable; changes remain safely queued locally.",
        }

    pending = get_pending_outbox(limit=20, db_path=db_path)
    synced_count = 0
    kb_updated = 0

    async with httpx.AsyncClient(timeout=8.0) as client:
        # 1. Drain outbox upstream idempotently
        if pending:
            batch = [
                {
                    "idempotency_key": item["idempotency_key"],
                    "event_type": item["event_type"],
                    "payload": json.loads(item["payload_json"]),
                    "created_at": item["created_at"],
                }
                for item in pending
            ]
            try:
                resp = await client.post(
                    f"{settings.sync_server_url}/api/sync/ingest",
                    json={"events": batch},
                )
                resp.raise_for_status()
                mark_outbox_synced([item["id"] for item in pending], db_path=db_path)
                synced_count = len(pending)
            except Exception as exc:
                for item in pending:
                    mark_outbox_failed(item["id"], str(exc), item["retry_count"], db_path=db_path)
                return {
                    "status": "partial_error",
                    "synced_events": 0,
                    "kb_updated": 0,
                    "message": f"Upload failed cleanly with backoff: {exc}",
                }

        # 2. Pull delta KB packs downstream
        try:
            manifest_resp = await client.get(f"{settings.sync_server_url}/api/sync/kb-manifest")
            manifest_resp.raise_for_status()
            manifest = manifest_resp.json()
            for pack in manifest.get("packs", []):
                pack_id = pack["pack_id"]
                pack_ver = pack["version"]
                state_key = f"kb_pack_version:{pack_id}"
                if get_sync_state(state_key, "", db_path=db_path) == pack_ver:
                    continue
                pack_resp = await client.get(f"{settings.sync_server_url}/api/sync/kb-pack/{pack_id}")
                pack_resp.raise_for_status()
                records = pack_resp.json().get("records", [])
                if records:
                    res = ingest_kb_records(records, db_path=db_path)
                    kb_updated += res["updated"]
                    set_sync_state(state_key, pack_ver, db_path=db_path)
        except Exception:
            # Upstream succeeded; KB pull failure is non-fatal
            pass

    set_sync_state("last_sync_at", utc_now_iso(), db_path=db_path)
    return {
        "status": "synced",
        "synced_events": synced_count,
        "kb_updated": kb_updated,
        "last_sync_at": get_sync_state("last_sync_at", "", db_path=db_path),
    }
