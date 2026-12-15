"""Lightweight local mock sync server to test offline outbox drain and delta KB pack pull."""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Offline Regional Voice & Text AI Mock Sync Server", version="0.1.0")

RECEIVED_EVENTS: dict[str, dict[str, Any]] = {}

DELTA_PACKS: dict[str, dict[str, Any]] = {
    "agri-rabi-update-v2": {
        "pack_id": "agri-rabi-update-v2",
        "version": "2.0.0",
        "records": [
            {
                "doc_key": "agri-wheat-rust-hi",
                "domain": "agri",
                "language": "hi",
                "title": "गेहूँ में पीला रतुआ (Yellow Rust) की पहचान",
                "source_name": "KVK रबी सलाह अपडेट v2",
                "version": "2.0.0",
                "keywords": "गेहूँ पीला रतुआ पत्ती wheat yellow rust rabi",
                "chunks": [
                    "लक्षण: गेहूँ की पत्तियों पर पीले रंग की धारियाँ और हल्दी जैसा पाउडर दिखाई देता है।",
                    "बचाव: प्रारंभिक अवस्था में ही नजदीकी KVK से अनुमोदित फफूंदनाशी की जानकारी लें और रोगरोधी किस्मों का उपयोग करें।"
                ],
            }
        ],
    },
    "stcet-campus-update-v1": {
        "pack_id": "stcet-campus-update-v1",
        "version": "1.0.0",
        "records": [
            {
                "doc_key": "edu-stcet-hod-en",
                "domain": "edu",
                "language": "en",
                "title": "St. Thomas College of Engineering and Technology — Computer Science H.O.D.",
                "source_name": "Verified Campus Directory Pack",
                "version": "1.0.0",
                "keywords": "St. Thomas College of Engineering and Technology STCET Computer Science CSE H.O.D. HOD Head of Department Mousami Dutta Kidderpore Kolkata",
                "chunks": [
                    "The H.O.D. (Head of Department) of Computer Science at St. Thomas College of Engineering and Technology is Mousami Dutta."
                ],
            }
        ],
    },
}


class SyncIngestRequest(BaseModel):
    events: list[dict[str, Any]]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "online", "service": "offline-regional-ai-sync-mock"}


@app.post("/api/sync/ingest")
async def ingest_events(req: SyncIngestRequest) -> dict[str, Any]:
    accepted = 0
    duplicates = 0
    for ev in req.events:
        key = ev.get("idempotency_key", "")
        if key in RECEIVED_EVENTS:
            duplicates += 1
        else:
            RECEIVED_EVENTS[key] = ev
            accepted += 1
    return {"accepted": accepted, "duplicates": duplicates, "total_stored": len(RECEIVED_EVENTS)}


@app.get("/api/sync/events")
async def list_received() -> dict[str, Any]:
    return {"count": len(RECEIVED_EVENTS), "events": list(RECEIVED_EVENTS.values())}


@app.get("/api/sync/kb-manifest")
async def kb_manifest() -> dict[str, Any]:
    return {
        "packs": [
            {"pack_id": pack_id, "version": pack["version"]}
            for pack_id, pack in DELTA_PACKS.items()
        ]
    }


@app.get("/api/sync/kb-pack/{pack_id}")
async def get_kb_pack(pack_id: str) -> dict[str, Any]:
    return DELTA_PACKS.get(pack_id, {"pack_id": pack_id, "version": "0.0.0", "records": []})
