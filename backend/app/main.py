from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
import threading
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from app.api.routes_audio import router as audio_router
from app.api.routes_kb import router as kb_router
from app.api.routes_query import router as query_router
from app.api.routes_sync import router as sync_router
from app.config import BASE_DIR, ensure_directories, settings
from app.db.database import init_db
from app.db.repositories import get_sync_state
from app.services.rag_service import ingest_kb_directory
from app.services.stt_service import preload_stt_model


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    ensure_directories()
    init_db()
    saved_profile = get_sync_state("active_profile", "")
    if saved_profile in {"light", "micro", "full"}:
        settings.profile = saved_profile  # type: ignore[assignment]
    ingest_kb_directory()
    threading.Thread(target=preload_stt_model, daemon=True).start()
    yield


app = FastAPI(
    title="Offline Regional Voice & Text AI API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_no_cache_for_html(request: Request, call_next) -> Response:
    response = await call_next(request)
    if request.url.path in {"/", "/index.html", "/sw.js"}:
        response.headers["Cache-Control"] = "no-store, must-revalidate"
    return response

app.include_router(query_router)
app.include_router(audio_router)
app.include_router(kb_router)
app.include_router(sync_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "offline-regional-ai-backend", "profile": settings.profile}


frontend_dist = BASE_DIR.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
