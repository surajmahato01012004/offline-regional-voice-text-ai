from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.db.repositories import list_kb_stats
from app.services.rag_service import ingest_kb_records, retrieve_context

router = APIRouter(prefix="/api/kb", tags=["kb"])


@router.get("/stats")
async def kb_stats() -> dict[str, Any]:
    return list_kb_stats()


@router.get("/search")
async def kb_search(q: str, domain: str = "general", lang: str = "hi") -> dict[str, Any]:
    return retrieve_context(query=q, domain=domain, preferred_lang=lang, top_k=5)


@router.post("/import")
async def import_kb_pack(pack_file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await pack_file.read()
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON pack file: {exc}") from exc

    records = data.get("records") if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise HTTPException(status_code=400, detail="Knowledge pack must be a JSON array or { records: [...] }.")

    res = ingest_kb_records(records)
    return {"imported": True, **res, "stats": list_kb_stats()}
