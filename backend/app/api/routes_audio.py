from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import AUDIO_DIR

router = APIRouter(prefix="/api", tags=["audio"])


@router.get("/audio/{clip_name}")
async def get_audio_clip(clip_name: str) -> FileResponse:
    safe_name = Path(clip_name).name
    target = AUDIO_DIR / safe_name
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Audio clip not found.")
    return FileResponse(str(target), media_type="audio/wav", filename=safe_name)
