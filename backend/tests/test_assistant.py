from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from app.db.database import init_db  # noqa: E402
from app.db.repositories import (  # noqa: E402
    enqueue_sync_event,
    get_pending_outbox,
    list_kb_stats,
    list_outbox_items,
    mark_outbox_synced,
)
from app.main import app  # noqa: E402
from app.services.rag_service import ingest_kb_directory, retrieve_context  # noqa: E402
from app.services.safety_service import detect_medical_red_flag  # noqa: E402
from app.services.tts_service import clean_text_for_tts  # noqa: E402


@pytest.fixture()
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "test_assistant.db"
    monkeypatch.setattr("app.config.DB_PATH", db_file)
    monkeypatch.setattr("app.db.database.DB_PATH", db_file)
    init_db(db_file)
    ingest_kb_directory(db_path=db_file)
    return db_file


def test_kb_ingestion_and_multilingual_rag(isolated_db: Path) -> None:
    stats = list_kb_stats(isolated_db)
    assert stats["total_chunks"] >= 15

    # Hindi paddy query
    hi_res = retrieve_context("धान की पत्तियों पर भूरे धब्बे", domain="agri", preferred_lang="hi", db_path=isolated_db)
    assert hi_res["grounded"] is True
    assert any("Brown Spot" in h["title"] for h in hi_res["hits"])

    # Bengali ORS query
    bn_res = retrieve_context("ডায়রিয়া ওআরএস", domain="health", preferred_lang="bn", db_path=isolated_db)
    assert bn_res["grounded"] is True
    assert any("ORS" in h["title"] for h in bn_res["hits"])

    # Urdu clean water query
    ur_res = retrieve_context("صاف پینے کا پانی", domain="edu", preferred_lang="ur", db_path=isolated_db)
    assert ur_res["grounded"] is True
    assert any(h["language"] == "ur" for h in ur_res["hits"])

    # Remembered college HOD query
    stcet_res = retrieve_context(
        "Who is the H.O.D. of Computer Science in St. Thomas College of Engineering and Technology?",
        domain="general",
        preferred_lang="en",
        db_path=isolated_db,
    )
    assert stcet_res["grounded"] is True
    assert any("Mousami Dutta" in h["chunk_text"] for h in stcet_res["hits"])


def test_missing_context_never_hangs(isolated_db: Path) -> None:
    res = retrieve_context("quantum superconducting qubit cooling", domain="agri", preferred_lang="en", db_path=isolated_db)
    assert res["grounded"] is False
    assert res["hits"] == []


def test_medical_red_flag_triage_all_languages() -> None:
    assert detect_medical_red_flag("सांप ने काट लिया है", "hi")["severity"] == "urgent"
    assert detect_medical_red_flag("সাপে কামড়েছে", "bn")["severity"] == "urgent"
    assert detect_medical_red_flag("سانپ نے کاٹ لیا", "ur")["severity"] == "urgent"
    assert detect_medical_red_flag("patient is unconscious and chest pain", "en")["severity"] == "urgent"
    assert detect_medical_red_flag("How to make ORS?", "en") is None


def test_outbox_idempotency(isolated_db: Path) -> None:
    e1 = enqueue_sync_event("feedback", {"rating": "up"}, idempotency_key="same-key-1", db_path=isolated_db)
    e2 = enqueue_sync_event("feedback", {"rating": "up"}, idempotency_key="same-key-1", db_path=isolated_db)
    assert e1["id"] == e2["id"]
    pending = get_pending_outbox(db_path=isolated_db)
    assert len(pending) == 1
    mark_outbox_synced([e1["id"]], db_path=isolated_db)
    summary = list_outbox_items(db_path=isolated_db)
    assert summary["pending_total"] == 0


def test_tts_text_cleanup() -> None:
    from app.services.tts_service import _expand_acronyms_for_tts, _split_script_segments

    assert clean_text_for_tts("**Hello** _world_ #1") == "Hello world 1"
    expanded = _expand_acronyms_for_tts("1 लीटर पानी में ORS घोलें और PHC जाएं।", "hi")
    assert "ओ आर एस" in expanded
    assert "पी एच सी" in expanded
    segs = _split_script_segments("नमस्ते! Rain is falling softly.", "hi")
    assert segs[0][0] == "hi"
    assert segs[1] == ("en", "Rain is falling softly.")


def test_api_micro_mode_and_text_stream(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "api_test.db"
    monkeypatch.setattr("app.config.DB_PATH", db_file)
    monkeypatch.setattr("app.db.database.DB_PATH", db_file)
    orig_profile = settings.profile
    settings.profile = "micro"
    try:
        with TestClient(app) as client:
            health_resp = client.get("/health")
            assert health_resp.status_code == 200

            # Grounded health query in micro mode
            resp = client.post(
                "/api/query/text",
                json={
                    "text": "How to prepare ORS for diarrhea?",
                    "input_lang": "en",
                    "output_lang": "en",
                    "domain": "health",
                    "tts_enabled": False,
                },
            )
            assert resp.status_code == 200
            body = resp.text
            assert '"rag_grounded": true' in body
            assert "ORS" in body
            assert "event: done" in body

            # Missing context query queues kb_gap_query in outbox without hanging
            gap_resp = client.post(
                "/api/query/text",
                json={
                    "text": "obscure_unindexed_topic_xyz",
                    "input_lang": "en",
                    "output_lang": "hi",
                    "domain": "agri",
                    "tts_enabled": False,
                },
            )
            assert gap_resp.status_code == 200
            assert "event: done" in gap_resp.text

            sync_resp = client.get("/api/sync/status")
            assert sync_resp.status_code == 200
            assert sync_resp.json()["outbox"]["pending_total"] >= 1
    finally:
        settings.profile = orig_profile


def test_sync_roundtrip_with_mock_server(isolated_db: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio
    from httpx import ASGITransport, AsyncClient

    sync_server_dir = BACKEND_DIR.parent / "sync_mock_server"
    if str(sync_server_dir) not in sys.path:
        sys.path.insert(0, str(sync_server_dir))
    import server as mock_server  # noqa: E402
    from app.services import sync_service  # noqa: E402

    enqueue_sync_event("feedback", {"rating": "up"}, idempotency_key="sync-test-1", db_path=isolated_db)

    orig_async_client = sync_service.httpx.AsyncClient

    def mock_client_factory(*args, **kwargs):
        return orig_async_client(transport=ASGITransport(app=mock_server.app), base_url="http://mock-sync")

    monkeypatch.setattr(sync_service, "httpx", type("H", (), {"AsyncClient": mock_client_factory}))
    monkeypatch.setattr(settings, "sync_server_url", "http://mock-sync")

    result = asyncio.run(sync_service.run_sync_once(db_path=isolated_db))
    assert result["status"] == "synced"
    assert result["synced_events"] == 1
    assert result["kb_updated"] >= 1
    assert list_outbox_items(db_path=isolated_db)["pending_total"] == 0

    # Verify pulled delta pack (wheat yellow rust) is immediately searchable offline
    rag = retrieve_context("गेहूँ में पीला रतुआ", domain="agri", preferred_lang="hi", db_path=isolated_db)
    assert rag["grounded"] is True
    assert any("गेहूँ" in h["title"] for h in rag["hits"])


def test_wav_decode_and_faster_whisper_array() -> None:
    import io
    import wave
    import numpy as np
    from app.services.stt_service import _decode_wav_to_float32_16k, transcribe_audio_bytes

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes((np.zeros(16000, dtype=np.int16)).tobytes())
    wav_bytes = buf.getvalue()

    arr = _decode_wav_to_float32_16k(wav_bytes)
    assert arr is not None
    assert arr.dtype == np.float32
    assert len(arr) == 16000

    res = transcribe_audio_bytes(wav_bytes, input_lang="en", filename="silence.wav")
    assert res["engine"] == "faster-whisper"
    assert isinstance(res["text"], str)


def test_stopwords_do_not_trigger_false_rag_grounding(isolated_db: Path) -> None:
    res = retrieve_context(
        "मैंने कहा, मुझे पड़ाई पड़ाई लिखाई में मल नहीं लगा, मुझे क्या करना चाही?",
        domain="edu",
        preferred_lang="hi",
        db_path=isolated_db,
    )
    assert res["grounded"] is False
    assert res["hits"] == []

    ur_res = retrieve_context(
        "پڑھائی میں توجہ بہتر بنانے کے 3 آسان طریقے بتائیں۔",
        domain="general",
        preferred_lang="ur",
        db_path=isolated_db,
    )
    assert ur_res["grounded"] is False
    assert ur_res["hits"] == []

    xmas_res = retrieve_context(
        "Christmas is coming. Give me idea how to prepare for this Christmas, how to make this Christmas unique.",
        domain="general",
        preferred_lang="bn",
        db_path=isolated_db,
    )
    assert xmas_res["grounded"] is False
    assert xmas_res["hits"] == []

    ors_res = retrieve_context(
        "How do I prepare ORS at home?",
        domain="general",
        preferred_lang="en",
        db_path=isolated_db,
    )
    assert ors_res["grounded"] is True


def test_translate_domain_uses_strict_translator_prompt() -> None:
    from app.services.safety_service import build_llm_messages

    msgs = build_llm_messages(
        query="I want to know the price for this product.",
        domain="translate",
        input_lang="en",
        output_lang="bn",
        rag_hits=[],
        safety_alert=None,
    )
    assert "Do NOT answer" in msgs[0]["content"]
    assert "Answer clearly" not in msgs[1]["content"]


def test_llm_auto_continues_on_length_cutoff(monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio
    from app.services import llm_service

    monkeypatch.setattr(settings, "profile", "A")
    seen_requests: list[dict] = []

    class _FakeResp:
        def __init__(self, lines: list[str]) -> None:
            self._lines = lines

        def raise_for_status(self) -> None:
            return None

        async def aiter_lines(self):
            for line in self._lines:
                yield line

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args) -> None:
            return None

    class _FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def stream(self, method: str, url: str, json: dict | None = None):
            import json as _json

            seen_requests.append(json or {})
            if len(seen_requests) == 1:
                lines = [
                    _json.dumps({"message": {"content": "Potatoes are great.\n* A"}, "done": False}),
                    _json.dumps({"message": {"content": ""}, "done": True, "done_reason": "length"}),
                ]
            else:
                lines = [
                    _json.dumps({"message": {"content": " general overview of potatoes!"}, "done": False}),
                    _json.dumps({"message": {"content": ""}, "done": True, "done_reason": "stop"}),
                ]
            return _FakeResp(lines)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args) -> None:
            return None

    monkeypatch.setattr(llm_service.httpx, "AsyncClient", _FakeClient)

    async def _collect():
        events = []
        async for ev in llm_service.generate_response_stream(
            query="Tell me about potatoes",
            domain="general",
            input_lang="en",
            output_lang="en",
            rag_result={"hits": [], "grounded": False},
            safety_alert=None,
        ):
            events.append(ev)
        return events

    events = asyncio.run(_collect())
    done_ev = [e for e in events if e["type"] == "done"][-1]
    assert len(seen_requests) == 2
    assert seen_requests[1]["messages"][-1] == {
        "role": "assistant",
        "content": "Potatoes are great.\n* A",
    }
    assert done_ev["full_text"] == "Potatoes are great.\n* A general overview of potatoes!"


def test_urdu_script_purity_guard() -> None:
    from app.services.llm_service import _has_script_violation, _sanitize_target_script
    from app.services.safety_service import build_llm_messages

    msgs = build_llm_messages(
        query="پینے کے پانی کو صاف کرنے کا آسان طریقہ کیا ہے؟",
        domain="general",
        input_lang="ur",
        output_lang="ur",
        rag_hits=[],
        safety_alert=None,
    )
    assert "اردو رسم الخط" in msgs[1]["content"]
    assert _has_script_violation("Okay, here are some Urdu lines:", "ur") is True
    assert _has_script_violation("बूंदा बांदी ہو رہی ہے", "ur") is True
    assert _has_script_violation("1 لیٹر پانی میں ORS ملائیں۔", "ur") is False
    # Hindi, Bengali, and English purity checks
    assert _has_script_violation("পড়ার সময় distractions এড়িয়ে চলুন", "bn") is True
    assert _has_script_violation("यह ध्यान रखें (Barish ki boondein)", "hi") is True
    assert _has_script_violation("Check the field हिंदी", "en") is True
    assert _sanitize_target_script("পড়ার সময় distractions এড়িয়ে চলুন", "bn") == "পড়ার সময় মনোযোগ নষ্টকারী বিষয় এড়িয়ে চলুন"
    assert _has_script_violation("অorato সলিউশন", "bn") is True
    assert _sanitize_target_script("অorato সলিউশন", "bn", strip_residual_foreign=True) == "অ সলিউশন"


def test_tts_studio_prosody_and_pauses() -> None:
    from app.services.tts_service import _build_synthesis_config, clean_text_for_tts

    formatted = clean_text_for_tts("**پانی صاف کریں**\n- پانی کو ابالیں\n- 108/112 پر کال کریں", lang="ur")
    assert "۔" in formatted
    assert "108, 112" in formatted
    cfg = _build_synthesis_config("ur")
    assert cfg is not None
    assert cfg.sentence_silence > 0.2
    assert cfg.normalize_audio is True
    assert cfg.length_scale >= 1.04


def test_export_feedback_endpoint(isolated_db: Path) -> None:
    enqueue_sync_event(
        event_type="feedback",
        payload={"message_id": "m1", "rating": "up", "domain": "edu", "lang": "bn"},
        idempotency_key="fb-export-test",
        db_path=isolated_db,
    )
    client = TestClient(app)
    resp = client.get("/api/export/feedback")
    assert resp.status_code == 200
    data = resp.json()
    assert data["app"] == "Offline Regional Voice & Text AI"
    assert data["outbox"]["pending_total"] >= 1


def test_bengali_stt_postprocessing_and_conditioning() -> None:
    import numpy as np
    from app.services.stt_service import _condition_audio_for_whisper, _postprocess_transcript

    # Silent clip should be flagged early
    silent = np.zeros(8000, dtype=np.float32)
    _, is_silent = _condition_audio_for_whisper(silent)
    assert is_silent is True

    # Quiet speech should be boosted and 50ms padded at both ends
    quiet = np.full(8000, 0.05, dtype=np.float32)
    conditioned, is_silent_speech = _condition_audio_for_whisper(quiet)
    assert is_silent_speech is False
    assert conditioned.size == 8000 + 1600

    # Bengali phonetic repairs
    repaired = _postprocess_transcript("বাচ্চা ডাইরি হোয়ছে, ঘরে কিভাবে ও আর এশ বানাম?", "bn")
    assert "ডায়রিয়া" in repaired
    assert "হয়েছে" in repaired
    assert "ORS" in repaired
    assert "বানাব" in repaired

    study_repaired = _postprocess_transcript("পারশোনায় মন্ বশানোর তিন্টি শহজ উপায় বলো।", "bn")
    assert "পড়াশোনায় মন বসানোর তিনটি সহজ উপায়" in study_repaired

    # Collapse trailing repetition loops & repair single Devanagari char slips
    assert _postprocess_transcript("বাচ্চা বাচ্চা বাচ্চা বাচ্চা বাচ্চা", "bn") == "বাচ্চা"
    assert _postprocess_transcript("बাচ্চা ভালো আছে", "bn") == "বাচ্চা ভালো আছে"
    assert _postprocess_transcript("বেগুনে পাতায় পকাধরেছে", "bn") == "বেগুনের পাতায় পোকা ধরেছে"





