from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import httpx
import numpy as np

from app.config import MODELS_DIR, settings

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_BENGALI_RE = re.compile(r"[\u0980-\u09FF]")
_ARABIC_URDU_RE = re.compile(r"[\u0600-\u06FF]")
_LATIN_RE = re.compile(r"[A-Za-z]")

_WHISPER_MODEL_CACHE: dict[str, Any] = {}


def get_stt_status() -> dict[str, Any]:
    whisper_cpp_bin = os.getenv("WHISPER_CPP_BIN") or shutil.which("whisper-cli") or shutil.which("main")
    whisper_cpp_model = os.getenv("WHISPER_CPP_MODEL")
    if whisper_cpp_bin and whisper_cpp_model and Path(whisper_cpp_model).exists():
        return {"available": True, "engine": "whisper.cpp", "model": Path(whisper_cpp_model).name}

    try:
        import faster_whisper  # noqa: F401

        return {
            "available": True,
            "engine": "faster-whisper",
            "model": settings.preset.whisper_model,
        }
    except ImportError:
        return {
            "available": False,
            "engine": "none",
            "model": settings.preset.whisper_model,
            "hint": "Install faster-whisper or set WHISPER_CPP_BIN & WHISPER_CPP_MODEL for offline voice transcription.",
        }


def _get_faster_whisper_model(model_size: str) -> Any:
    if model_size not in _WHISPER_MODEL_CACHE:
        from faster_whisper import WhisperModel

        local_turbo_dir = MODELS_DIR / "whisper" / "turbo-local"
        if model_size in {"turbo", "turbo-local"} and local_turbo_dir.exists():
            _WHISPER_MODEL_CACHE[model_size] = WhisperModel(
                str(local_turbo_dir),
                device="cpu",
                compute_type="int8",
                cpu_threads=max(4, os.cpu_count() or 4),
                local_files_only=True,
            )
        else:
            _WHISPER_MODEL_CACHE[model_size] = WhisperModel(
                model_size,
                device="cpu",
                compute_type="int8",
                cpu_threads=max(4, os.cpu_count() or 4),
                download_root=str(MODELS_DIR / "whisper"),
            )
    return _WHISPER_MODEL_CACHE[model_size]


def _decode_wav_to_float32_16k(audio_bytes: bytes) -> np.ndarray | None:
    """Decode PCM WAV directly via stdlib wave + numpy, bypassing PyAV av.open() compatibility issues."""
    if len(audio_bytes) < 44 or audio_bytes[:4] != b"RIFF":
        return None
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            n_channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
    except Exception:
        return None

    if not frames or sampwidth != 2:
        return None

    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if n_channels > 1:
        samples = samples.reshape(-1, n_channels).mean(axis=1)

    if framerate != 16000 and len(samples) > 1:
        target_len = max(1, int(round(len(samples) * 16000.0 / framerate)))
        x_old = np.linspace(0.0, 1.0, num=len(samples), endpoint=False)
        x_new = np.linspace(0.0, 1.0, num=target_len, endpoint=False)
        samples = np.interp(x_new, x_old, samples).astype(np.float32)

    return samples


def _restore_script_if_needed(transcript: str, input_lang: str) -> str:
    """Restore phonetic Devanagari/Latin Whisper output into target Bengali or Urdu script when LLM is active."""
    if not transcript or not settings.preset.use_llm:
        return transcript

    needs_bn = input_lang == "bn" and not _BENGALI_RE.search(transcript) and (
        _DEVANAGARI_RE.search(transcript) or _LATIN_RE.search(transcript)
    )
    needs_ur = input_lang == "ur" and not _ARABIC_URDU_RE.search(transcript) and (
        _DEVANAGARI_RE.search(transcript) or _LATIN_RE.search(transcript)
    )
    if not (needs_bn or needs_ur):
        return transcript

    if needs_bn:
        prompt = (
            "Whisper wrote spoken Bengali phonetically in Devanagari/Latin letters.\n"
            "Sound out the syllables as everyday spoken Bengali (e.g. अमी/ami=আমি, की भाबे/ki bhabe=কীভাবে, "
            "बालो/bhalo=ভালো, केमन/kemon=কেমন) and restore the exact Bengali sentence in Bengali script (বাংলা).\n"
            "Output ONLY the restored Bengali text.\n\n"
            f"Transcript: {transcript}\nBengali:"
        )
    else:
        prompt = (
            "Convert this phonetic Devanagari/Latin transcript of spoken Urdu into natural Urdu script (اردو). "
            "Output ONLY the Urdu text.\n\n"
            f"Transcript: {transcript}\nUrdu:"
        )

    try:
        resp = httpx.post(
            f"{settings.ollama_url}/api/generate",
            json={
                "model": settings.preset.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 120},
            },
            timeout=12.0,
        )
        resp.raise_for_status()
        restored = resp.json().get("response", "").strip().splitlines()[0].strip()
        if restored:
            return restored
    except Exception:
        pass
    return transcript


def transcribe_audio_bytes(audio_bytes: bytes, input_lang: str = "hi", filename: str = "recording.wav") -> dict[str, Any]:
    suffix = Path(filename).suffix or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(audio_bytes)
        tmp_path = Path(tmp.name)

    try:
        # 1. Try whisper.cpp binary if configured
        whisper_cpp_bin = os.getenv("WHISPER_CPP_BIN") or shutil.which("whisper-cli")
        whisper_cpp_model = os.getenv("WHISPER_CPP_MODEL")
        if whisper_cpp_bin and whisper_cpp_model and Path(whisper_cpp_model).exists():
            cmd = [
                whisper_cpp_bin,
                "-m",
                whisper_cpp_model,
                "-l",
                input_lang if input_lang in {"hi", "en", "bn", "ur"} else "auto",
                "-nt",
                "-f",
                str(tmp_path),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45, check=False)
            text = proc.stdout.strip()
            if proc.returncode == 0 and text:
                return {
                    "text": text,
                    "language": input_lang,
                    "confidence": 0.85,
                    "engine": "whisper.cpp",
                }

        # 2. Try faster-whisper (CTranslate2 INT8)
        try:
            model = _get_faster_whisper_model(settings.preset.whisper_model)
        except ImportError as exc:
            raise RuntimeError(
                "Offline speech-to-text engine (faster-whisper or whisper.cpp) is not installed on this machine yet. "
                "Please type your query or install faster-whisper / whisper.cpp."
            ) from exc

        wav_samples = _decode_wav_to_float32_16k(audio_bytes)
        audio_input: Any = wav_samples if wav_samples is not None else str(tmp_path)
        lang_hint = input_lang if input_lang in {"hi", "en", "bn", "ur"} else None

        try:
            segments, info = model.transcribe(
                audio_input,
                language=lang_hint,
                condition_on_previous_text=False,
                no_speech_threshold=0.6,
                vad_filter=True,
                beam_size=1,
            )
            transcript = " ".join(seg.text.strip() for seg in segments).strip()
        except Exception as exc:
            raise RuntimeError(f"Offline voice transcription failed: {exc}") from exc

        transcript = _restore_script_if_needed(transcript, input_lang)

        return {
            "text": transcript,
            "language": getattr(info, "language", input_lang) or input_lang,
            "confidence": round(float(getattr(info, "language_probability", 0.8)), 3),
            "engine": "faster-whisper",
        }
    finally:
        tmp_path.unlink(missing_ok=True)
