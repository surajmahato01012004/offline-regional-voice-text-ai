from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import PROFILE_PRESETS, SUPPORTED_LANGUAGES, StorageProfile, settings
from app.db.repositories import get_sync_state, list_kb_stats, list_outbox_items, set_sync_state
from app.services.llm_service import check_ollama_status
from app.services.stt_service import get_stt_status
from app.services.sync_service import check_sync_connectivity, run_sync_once
from app.services.tts_service import get_tts_status

router = APIRouter(prefix="/api", tags=["sync-and-diagnostics"])


class ProfileSwitchRequest(BaseModel):
    profile: StorageProfile


@router.get("/sync/status")
async def sync_status() -> dict[str, Any]:
    connectivity = await check_sync_connectivity()
    outbox = list_outbox_items(limit=25)
    return {
        "connectivity": connectivity,
        "sync_mode": settings.sync_mode,
        "last_sync_at": get_sync_state("last_sync_at", ""),
        "outbox": outbox,
    }


@router.post("/sync/now")
async def sync_now() -> dict[str, Any]:
    return await run_sync_once()


@router.post("/settings/profile")
async def switch_profile(req: ProfileSwitchRequest) -> dict[str, Any]:
    settings.profile = req.profile
    set_sync_state("active_profile", req.profile)
    preset = settings.preset
    return {
        "profile": preset.id,
        "label": preset.label,
        "footprint_label": preset.footprint_label,
        "use_llm": preset.use_llm,
        "ollama_model": preset.ollama_model,
        "whisper_model": preset.whisper_model,
    }


@router.get("/diagnostics")
async def diagnostics() -> dict[str, Any]:
    ollama = await check_ollama_status()
    stt = get_stt_status()
    tts = get_tts_status()
    kb = list_kb_stats()
    outbox = list_outbox_items(limit=10)
    preset = settings.preset
    return {
        "active_profile": {
            "id": preset.id,
            "label": preset.label,
            "footprint_label": preset.footprint_label,
            "use_llm": preset.use_llm,
            "ollama_model": preset.ollama_model,
            "whisper_model": preset.whisper_model,
        },
        "available_profiles": [
            {
                "id": p.id,
                "label": p.label,
                "footprint_label": p.footprint_label,
                "use_llm": p.use_llm,
            }
            for p in PROFILE_PRESETS.values()
        ],
        "languages": SUPPORTED_LANGUAGES,
        "ollama": ollama,
        "stt": stt,
        "tts": tts,
        "kb": kb,
        "pending_sync": outbox["pending_total"],
    }


@router.get("/export/feedback")
async def export_feedback() -> JSONResponse:
    """Downloadable JSON report of friend test ratings and waiting-box questions."""
    outbox = list_outbox_items(limit=200)
    kb = list_kb_stats()
    payload = {
        "app": "Offline Regional Voice & Text AI",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "active_profile": settings.preset.id,
        "ollama_model": settings.preset.ollama_model,
        "kb_stats": kb,
        "outbox": outbox,
    }
    return JSONResponse(
        content=payload,
        headers={"Content-Disposition": 'attachment; filename="offline-ai-feedback-report.json"'},
    )
