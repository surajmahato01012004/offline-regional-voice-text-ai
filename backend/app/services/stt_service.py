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
_REPEAT_WORD_LOOP_RE = re.compile(r"(\S+)(?:\s+\1){3,}")

_WHISPER_INITIAL_PROMPTS: dict[str, str] = {
    "bn": "আমি বাংলায় কথা বলছি। ধানের পাতায় বাদামী দাগ, বেগুনের পাতায় পোকা, বাচ্চার ডায়রিয়া, ও আর এস, পড়াশোনা, তুমি কি আমাকে শুনতে পাচ্ছ?",
    "hi": "मैं हिन्दी में सवाल पूछ रहा हूँ। धान की पत्तियां, ओ आर एस घोल, पढ़ाई और सामान्य जानकारी।",
    "ur": "میں اردو میں سوال پوچھ رہا ہوں۔ فصل، صحت، تعلیم اور روزمرہ کی معلومات۔",
    "en": "Asking a question about farming, healthcare, ORS, studying, or translation.",
}

_BENGALI_PHONETIC_FIXES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"ও\s*আর\s*(?:এস|এশ|এস্)|ওআর(?:এস|এশ)"), "ORS"),
    (re.compile(r"(?<!\S)(?:হেছে|হোয়ছে|হয়ছে|হোয়\s+ছে)(?=[\s।?,!]|$)"), "হয়েছে"),
    (re.compile(r"(?<!\S)(?:পারশোনায়|পাশনায়|পরাশোনায়|পারশ্নায়)(?=[\s।?,!]|$)"), "পড়াশোনায়"),
    (re.compile(r"(?<!\S)বেগুনে(?=\s+(?:পাতায়|রোগ|পোকা|গাছ))"), "বেগুনের"),
    (re.compile(r"(?:পকাধরেছে|পোকাধরেছে)"), "পোকা ধরেছে"),
    (re.compile(r"(?<!\S)মন্(?=[\s।?,!]|$)"), "মন"),
    (re.compile(r"(?<!\S)বশানোর(?=[\s।?,!]|$)"), "বসানোর"),
    (re.compile(r"(?<!\S)বশানো(?=[\s।?,!]|$)"), "বসানো"),
    (re.compile(r"(?<!\S)তিন্টি(?=[\s।?,!]|$)"), "তিনটি"),
    (re.compile(r"(?<!\S)শহজ(?=[\s।?,!]|$)"), "সহজ"),
    (re.compile(r"(?<!\S)(?:করোম|করুম|করোগ)(?=[\s।?,!]|$)"), "করব"),
    (re.compile(r"(?<!\S)(?:বানাম|বানামু|বানাম্য়)(?=[\s।?,!]|$)"), "বানাব"),
    (re.compile(r"(?<!\S)শুন্তে(?=[\s।?,!]|$)"), "শুনতে"),
    (re.compile(r"(?<!\S)(?:পাছো|পাচ্ছো)(?=[\s।?,!]|$)"), "পাচ্ছ"),
    (re.compile(r"(?<!\S)(?:জাচ্ছে|জাছে)(?=[\s।?,!]|$)"), "যাচ্ছে"),
    (re.compile(r"(?<!\S)(?:বাদানি|বাদামি)(?=[\s।?,!]|$)"), "বাদামী"),
    (re.compile(r"(?<!\S)বাচা(?=[\s।?,!]|$)"), "বাচ্চা"),
    (re.compile(r"(?<!\S)ধানে\s+পাতায়"), "ধানের পাতায়"),
]

_WHISPER_MODEL_CACHE: dict[str, Any] = {}
_SUPPRESS_CACHE: dict[tuple[str, str], list[int]] = {}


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

        optimal_threads = min(6, max(4, (os.cpu_count() or 6) // 2))
        local_turbo_dir = MODELS_DIR / "whisper" / "turbo-local"
        if model_size in {"turbo", "turbo-local"} and (local_turbo_dir / "model.bin").exists():
            _WHISPER_MODEL_CACHE[model_size] = WhisperModel(
                str(local_turbo_dir),
                device="cpu",
                compute_type="int8",
                cpu_threads=optimal_threads,
                local_files_only=True,
            )
        else:
            whisper_dir = MODELS_DIR / "whisper"
            has_cached = whisper_dir.exists() and any(whisper_dir.glob("models--*"))
            allow_dl = os.getenv("APNASATHI_ALLOW_LAZY_STT_DOWNLOAD", "0") == "1"
            if not has_cached and not allow_dl:
                raise RuntimeError(
                    "Offline voice model is not downloaded in backend/models/whisper/ yet. "
                    "Run 'python scripts/setup_models.py' once (or copy backend/models from USB), or type your question."
                )
            _WHISPER_MODEL_CACHE[model_size] = WhisperModel(
                model_size,
                device="cpu",
                compute_type="int8",
                cpu_threads=optimal_threads,
                download_root=str(whisper_dir),
                local_files_only=has_cached and not allow_dl,
            )
    return _WHISPER_MODEL_CACHE[model_size]


def _get_suppress_tokens(model: Any, model_size: str, input_lang: str) -> list[int]:
    """Suppress non-target scripts (e.g. English/Devanagari tokens during Bengali voice input)."""
    key = (model_size, input_lang)
    if key in _SUPPRESS_CACHE:
        return _SUPPRESS_CACHE[key]

    pattern_map = {
        "bn": re.compile(r"[A-Za-z\u0900-\u097F\u0600-\u06FF\u4E00-\u9FFF]"),
        "hi": re.compile(r"[\u0980-\u09FF\u0600-\u06FF\u4E00-\u9FFF]"),
        "ur": re.compile(r"[\u0900-\u097F\u0980-\u09FF\u4E00-\u9FFF]"),
    }
    pat = pattern_map.get(input_lang)
    tok = getattr(model, "hf_tokenizer", None)
    suppress = [-1]
    if pat is not None and tok is not None:
        max_tid = getattr(tok, "eot", None) or 50257
        try:
            for tid in range(min(50257, int(max_tid))):
                decoded = tok.decode([tid])
                if pat.search(decoded):
                    suppress.append(tid)
        except Exception:
            pass
    _SUPPRESS_CACHE[key] = suppress
    return suppress


def preload_stt_model() -> None:
    """Warm up Whisper weights and Bengali suppress mask at server startup so first Speak click is fast."""
    try:
        m = _get_faster_whisper_model(settings.preset.whisper_model)
        _get_suppress_tokens(m, settings.preset.whisper_model, "bn")
    except Exception:
        pass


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


def _condition_audio_for_whisper(samples: np.ndarray) -> tuple[np.ndarray, bool]:
    """Normalize mic loudness cleanly and pad 50ms edges so Whisper never clips initial syllables."""
    if samples.size < 1600:
        return samples, True

    rms = float(np.sqrt(np.mean(np.square(samples))))
    peak = float(np.max(np.abs(samples)))
    if rms < 0.002 and peak < 0.015:
        return samples, True

    if 0.004 < peak < 0.35:
        gain = min(12.0, 0.72 / peak)
        samples = np.clip(samples * gain, -1.0, 1.0).astype(np.float32)

    pad = np.zeros(800, dtype=np.float32)  # 50ms at 16 kHz
    padded = np.concatenate([pad, samples, pad])
    return padded, False


def _map_stray_devanagari_in_bengali(text: str) -> str:
    """Fast 0ms ISCII offset fix when Whisper mixes single Devanagari consonants like 'बাচ্চা'."""
    if not _BENGALI_RE.search(text) or not _DEVANAGARI_RE.search(text):
        return text

    out_chars: list[str] = []
    for ch in text:
        code = ord(ch)
        if 0x0905 <= code <= 0x0939 or 0x093E <= code <= 0x094D or code in {0x0901, 0x0902, 0x0903, 0x0964}:
            mapped = chr(code + 0x80)
            if mapped == "ৰ":  # fallback
                mapped = "র"
            out_chars.append(mapped)
        else:
            out_chars.append(ch)
    return "".join(out_chars)


def _collapse_repetition_loops(text: str) -> str:
    """Trim Whisper end-of-clip repetition loops like 'য়ায়ে য়ায়ে য়ায়ে...'."""
    collapsed = _REPEAT_WORD_LOOP_RE.sub(r"\1", text).replace("\uFFFD", "")
    return re.sub(r"\s{2,}", " ", collapsed).strip()


def _restore_script_if_needed(transcript: str, input_lang: str) -> str:
    """Restore purely Devanagari/Latin Whisper output into Bengali or Urdu when zero target script is present."""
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
            timeout=4.0,
        )
        resp.raise_for_status()
        restored = resp.json().get("response", "").strip().splitlines()[0].strip()
        if restored:
            return restored
    except Exception:
        pass
    return transcript


def _postprocess_transcript(transcript: str, input_lang: str) -> str:
    """Clean prompt echoes, repetition loops, stray Devanagari chars, and Bengali phonetic slips."""
    cleaned = _collapse_repetition_loops(transcript.strip())
    if not cleaned:
        return ""

    anchor = _WHISPER_INITIAL_PROMPTS.get(input_lang, "")
    if anchor and cleaned == anchor:
        return ""

    if input_lang == "bn":
        cleaned = _map_stray_devanagari_in_bengali(cleaned)

    cleaned = _restore_script_if_needed(cleaned, input_lang)

    if input_lang == "bn":
        for pat, repl in _BENGALI_PHONETIC_FIXES:
            cleaned = pat.sub(repl, cleaned)
        if any(w in cleaned for w in ("ORS", "বাচ্চা", "ঘরে", "পায়খানা")):
            cleaned = re.sub(r"(?<!\S)(?:ডাইরি|ডায়েরি|ডায়েরি)(?=[\s।?,!]|$)", "ডায়রিয়া", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()

    return cleaned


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
            text = _postprocess_transcript(proc.stdout.strip(), input_lang)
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
        if wav_samples is not None:
            conditioned, is_silent = _condition_audio_for_whisper(wav_samples)
            if is_silent:
                return {
                    "text": "",
                    "language": input_lang,
                    "confidence": 0.0,
                    "engine": "faster-whisper",
                }
            audio_input: Any = conditioned
        else:
            audio_input = str(tmp_path)

        lang_hint = input_lang if input_lang in {"hi", "en", "bn", "ur"} else None
        suppress_ids = _get_suppress_tokens(model, settings.preset.whisper_model, input_lang)

        try:
            segments, info = model.transcribe(
                audio_input,
                language=lang_hint,
                initial_prompt=_WHISPER_INITIAL_PROMPTS.get(input_lang),
                suppress_tokens=suppress_ids,
                condition_on_previous_text=False,
                without_timestamps=True,
                temperature=0.0,
                compression_ratio_threshold=1.8,
                max_new_tokens=96,
                no_speech_threshold=0.55,
                vad_filter=True,
                vad_parameters={
                    "threshold": 0.35,
                    "min_speech_duration_ms": 120,
                    "speech_pad_ms": 300,
                },
                beam_size=1,
            )
            transcript = " ".join(seg.text.strip() for seg in segments).strip()
        except Exception as exc:
            raise RuntimeError(f"Offline voice transcription failed: {exc}") from exc

        transcript = _postprocess_transcript(transcript, input_lang)

        return {
            "text": transcript,
            "language": getattr(info, "language", input_lang) or input_lang,
            "confidence": round(float(getattr(info, "language_probability", 0.8)), 3),
            "engine": "faster-whisper",
        }
    finally:
        tmp_path.unlink(missing_ok=True)
