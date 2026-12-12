from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any, AsyncIterator

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import SUPPORTED_LANGUAGES
from app.db.repositories import (
    add_message,
    create_conversation,
    enqueue_sync_event,
    get_conversation_messages,
    list_conversations,
)
from app.services.llm_service import generate_response_stream
from app.services.rag_service import retrieve_context
from app.services.safety_service import detect_medical_red_flag
from app.services.stt_service import transcribe_audio_bytes
from app.services.tts_service import synthesize_speech

router = APIRouter(prefix="/api", tags=["query"])


class TextQueryRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)
    conversation_id: str | None = None
    input_lang: str = "hi"
    output_lang: str = "hi"
    domain: str = "general"
    tts_enabled: bool = True


class FeedbackRequest(BaseModel):
    message_id: str
    rating: str = Field(..., pattern="^(up|down)$")
    note: str = ""
    domain: str = "general"
    language: str = "hi"


def _sse_event(event_name: str, data: dict[str, Any]) -> str:
    return f"event: {event_name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _normalize_lang(lang: str) -> str:
    return lang if lang in SUPPORTED_LANGUAGES else "en"


async def _run_unified_query_stream(
    query_text: str,
    input_mode: str,
    conversation_id: str | None,
    input_lang: str,
    output_lang: str,
    domain: str,
    tts_enabled: bool,
    transcript_confidence: float | None = None,
) -> AsyncIterator[str]:
    in_lang = _normalize_lang(input_lang)
    out_lang = _normalize_lang(output_lang)

    if not conversation_id:
        conv = create_conversation(
            title=query_text[:60],
            input_lang=in_lang,
            output_lang=out_lang,
            domain=domain,
        )
        conversation_id = conv["id"]

    user_msg = add_message(
        conversation_id=conversation_id,
        role="user",
        content=query_text,
        input_mode=input_mode,
        input_lang=in_lang,
        output_lang=out_lang,
        transcript_confidence=transcript_confidence,
    )

    safety_alert = detect_medical_red_flag(query_text, out_lang) if domain in {"health", "general"} else None
    if domain == "translate":
        rag_result = {"hits": [], "grounded": False, "top_score": 0.0}
    else:
        rag_result = retrieve_context(query_text, domain=domain, preferred_lang=out_lang)
    hits = rag_result["hits"]
    grounded = rag_result["grounded"]

    seen_citations: set[tuple[str, str]] = set()
    citations: list[dict[str, Any]] = []
    for h in hits:
        key = (h["title"], h["source_name"])
        if key in seen_citations:
            continue
        seen_citations.add(key)
        citations.append(
            {
                "title": h["title"],
                "source_name": h["source_name"],
                "language": h["language"],
                "domain": h["domain"],
                "score": h["score"],
            }
        )

    kb_gap_logged = False
    if not grounded and domain != "translate":
        enqueue_sync_event(
            event_type="kb_gap_query",
            payload={
                "query_preview": query_text[:200],
                "domain": domain,
                "input_lang": in_lang,
                "output_lang": out_lang,
            },
            idempotency_key=f"gap-{uuid.uuid4()}",
        )
        kb_gap_logged = True

    yield _sse_event(
        "meta",
        {
            "conversation_id": conversation_id,
            "user_message": user_msg,
            "transcript": query_text if input_mode == "voice" else None,
            "transcript_confidence": transcript_confidence,
            "rag_grounded": grounded,
            "rag_top_score": rag_result["top_score"],
            "citations": citations,
            "safety_alert": safety_alert,
            "kb_gap_logged": kb_gap_logged,
        },
    )

    full_text = ""
    engine_mode = "llm"
    async for chunk in generate_response_stream(
        query=query_text,
        domain=domain,
        input_lang=in_lang,
        output_lang=out_lang,
        rag_result=rag_result,
        safety_alert=safety_alert,
    ):
        if chunk["type"] == "token":
            engine_mode = chunk.get("engine_mode", engine_mode)
            yield _sse_event("token", {"delta": chunk["delta"], "engine_mode": engine_mode})
        elif chunk["type"] == "done":
            full_text = chunk["full_text"]
            engine_mode = chunk.get("engine_mode", engine_mode)

    tts_info: dict[str, Any] = {
        "audio_url": None,
        "engine": "disabled",
        "clean_text": full_text,
        "browser_tts_fallback": False,
    }
    if tts_enabled and full_text:
        tts_info = await asyncio.to_thread(synthesize_speech, full_text, out_lang)
        yield _sse_event("audio", tts_info)

    assistant_msg = add_message(
        conversation_id=conversation_id,
        role="assistant",
        content=full_text,
        input_mode=input_mode,
        input_lang=in_lang,
        output_lang=out_lang,
        citations=citations,
        safety_alert=safety_alert,
        audio_url=tts_info.get("audio_url"),
        engine_mode=engine_mode,
    )

    yield _sse_event(
        "done",
        {
            "conversation_id": conversation_id,
            "message": assistant_msg,
            "full_text": full_text,
            "engine_mode": engine_mode,
            "tts": tts_info,
        },
    )


@router.post("/query/text")
async def query_text(req: TextQueryRequest) -> StreamingResponse:
    stream = _run_unified_query_stream(
        query_text=req.text.strip(),
        input_mode="text",
        conversation_id=req.conversation_id,
        input_lang=req.input_lang,
        output_lang=req.output_lang,
        domain=req.domain,
        tts_enabled=req.tts_enabled,
    )
    return StreamingResponse(stream, media_type="text/event-stream")


@router.post("/query/voice")
async def query_voice(
    audio: UploadFile = File(...),
    conversation_id: str | None = Form(default=None),
    input_lang: str = Form(default="hi"),
    output_lang: str = Form(default="hi"),
    domain: str = Form(default="general"),
    tts_enabled: bool = Form(default=True),
) -> StreamingResponse:
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio recording received.")

    try:
        stt_result = transcribe_audio_bytes(
            audio_bytes=audio_bytes,
            input_lang=_normalize_lang(input_lang),
            filename=audio.filename or "recording.wav",
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    transcript = stt_result.get("text", "").strip()
    if not transcript:
        raise HTTPException(status_code=422, detail="Could not hear speech clearly. Please try again closer to the mic.")

    stream = _run_unified_query_stream(
        query_text=transcript,
        input_mode="voice",
        conversation_id=conversation_id or None,
        input_lang=input_lang,
        output_lang=output_lang,
        domain=domain,
        tts_enabled=tts_enabled,
        transcript_confidence=stt_result.get("confidence"),
    )
    return StreamingResponse(stream, media_type="text/event-stream")


@router.get("/conversations")
async def get_conversations() -> dict[str, Any]:
    return {"conversations": list_conversations()}


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: str) -> dict[str, Any]:
    return {"messages": get_conversation_messages(conversation_id)}


@router.post("/feedback")
async def submit_feedback(req: FeedbackRequest) -> dict[str, Any]:
    event = enqueue_sync_event(
        event_type="feedback",
        payload=req.model_dump(),
        idempotency_key=f"fb-{req.message_id}-{req.rating}",
    )
    return {"queued": True, "event_id": event["id"]}
