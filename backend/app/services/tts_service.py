from __future__ import annotations

import io
import re
import shutil
import subprocess
import uuid
import wave
from pathlib import Path
from typing import Any

from app.config import AUDIO_DIR, MODELS_DIR, SUPPORTED_LANGUAGES, ensure_directories

_MARKDOWN_CLEAN_RE = re.compile(r"[*_`#>]+")
_LATIN_SEGMENT_RE = re.compile(r"([A-Za-z][A-Za-z0-9'.,!?:;\- ]*[A-Za-z0-9.!?]|[A-Za-z]{2,})")

_ACRONYM_MAP: dict[str, dict[str, str]] = {
    "hi": {
        "ORS": "ओ आर एस",
        "PHC": "पी एच सी",
        "KVK": "के वी के",
        "UPI": "यू पी आई",
        "OTP": "ओ टी पी",
        "CSC": "सी एस सी",
        "PIN": "पिन",
        "QR": "क्यू आर",
        "SMS": "एस एम एस",
        "PM-KISAN": "पी एम किसान",
        "ASHA": "आशा",
    },
    "bn": {
        "ORS": "ও আর এস",
        "PHC": "পি এইচ সি",
        "KVK": "কে ভি কে",
        "UPI": "ইউ পি আই",
        "OTP": "ও টি পি",
        "CSC": "সি এস সি",
        "PIN": "পিন",
        "QR": "কিউ আর",
        "SMS": "এস এম এস",
        "ASHA": "আশা",
    },
    "ur": {
        "ORS": "او آر ایس",
        "PHC": "پی ایچ سی",
        "KVK": "کے وی کے",
        "UPI": "یو پی آئی",
        "OTP": "او ٹی پی",
        "CSC": "سی ایس سی",
        "PIN": "پِن",
        "QR": "کیو آر",
        "SMS": "ایس ایم ایس",
        "ASHA": "آشا",
    },
}

_VOICE_PROFILES: dict[str, dict[str, float]] = {
    "ur": {"length_scale": 1.06, "noise_scale": 0.45, "noise_w_scale": 0.45, "sentence_silence": 0.28},
    "hi": {"length_scale": 1.04, "noise_scale": 0.45, "noise_w_scale": 0.35, "sentence_silence": 0.26},
    "bn": {"length_scale": 1.04, "noise_scale": 0.45, "noise_w_scale": 0.35, "sentence_silence": 0.26},
    "en": {"length_scale": 1.03, "noise_scale": 0.50, "noise_w_scale": 0.50, "sentence_silence": 0.26},
}

_BULLET_LINE_RE = re.compile(r"^\s*[-•]+\s*")
_SENTENCE_END_CHARS = (".", "!", "?", "।", "۔", "؟", ":", ",")


def clean_text_for_tts(text: str, lang: str = "en") -> str:
    cleaned = _MARKDOWN_CLEAN_RE.sub("", text)
    cleaned = re.sub(r"(\d+)\s*/\s*(\d+)", r"\1, \2", cleaned)
    cleaned = cleaned.replace("—", ", ").replace("–", ", ")

    lines = [ _BULLET_LINE_RE.sub("", ln).strip() for ln in cleaned.splitlines() ]
    lines = [ ln for ln in lines if ln ]
    if len(lines) > 1:
        end_mark = "۔" if lang == "ur" else ("।" if lang in {"hi", "bn"} else ".")
        normalized_lines: list[str] = []
        for idx, ln in enumerate(lines):
            if idx < len(lines) - 1 and not ln.endswith(_SENTENCE_END_CHARS):
                normalized_lines.append(f"{ln}{end_mark}")
            else:
                normalized_lines.append(ln)
        cleaned = " ".join(normalized_lines)
    else:
        cleaned = lines[0] if lines else ""

    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _expand_acronyms_for_tts(text: str, lang: str) -> str:
    mapping = _ACRONYM_MAP.get(lang)
    if not mapping:
        return text
    out = text
    for abbr, spoken in mapping.items():
        out = re.sub(rf"\b{re.escape(abbr)}\b", spoken, out)
    return out


def _split_script_segments(text: str, default_lang: str) -> list[tuple[str, str]]:
    """Split mixed text so English segments speak with en_US and Indic segments speak with their native voice."""
    if default_lang == "en":
        return [("en", text)]

    segments: list[tuple[str, str]] = []
    pos = 0
    for match in _LATIN_SEGMENT_RE.finditer(text):
        start, end = match.span()
        if start > pos:
            native_part = text[pos:start].strip()
            if native_part:
                segments.append((default_lang, native_part))
        latin_part = match.group(0).strip()
        if latin_part:
            segments.append(("en", latin_part))
        pos = end
    if pos < len(text):
        tail = text[pos:].strip()
        if tail:
            segments.append((default_lang, tail))

    return segments or [(default_lang, text)]


def _find_piper_model(lang: str) -> Path | None:
    piper_dir = MODELS_DIR / "piper"
    voice_name = SUPPORTED_LANGUAGES.get(lang, SUPPORTED_LANGUAGES["en"])["piper_voice"]
    exact = piper_dir / f"{voice_name}.onnx"
    if exact.exists():
        return exact
    matches = sorted(piper_dir.glob(f"{lang}*.onnx"))
    return matches[0] if matches else None


def get_tts_status() -> dict[str, Any]:
    piper_voices = {lang: (_find_piper_model(lang) is not None) for lang in SUPPORTED_LANGUAGES}
    piper_cli = shutil.which("piper")
    has_pyttsx3 = False
    try:
        import pyttsx3  # noqa: F401

        has_pyttsx3 = True
    except ImportError:
        pass
    return {
        "piper_cli": bool(piper_cli),
        "piper_voices_present": piper_voices,
        "pyttsx3_available": has_pyttsx3,
        "browser_fallback_supported": True,
    }


_PIPER_VOICE_CACHE: dict[str, Any] = {}


def _load_piper_voice(model_path: Path) -> Any:
    key = str(model_path)
    if key not in _PIPER_VOICE_CACHE:
        try:
            from piper_tts.voice import PiperVoice  # type: ignore
        except ImportError:
            from piper.voice import PiperVoice  # type: ignore
        _PIPER_VOICE_CACHE[key] = PiperVoice.load(key)
    return _PIPER_VOICE_CACHE[key]


def _build_synthesis_config(lang: str) -> Any | None:
    profile = _VOICE_PROFILES.get(lang, _VOICE_PROFILES["en"])
    try:
        from piper_tts.config import SynthesisConfig  # type: ignore
    except ImportError:
        try:
            from piper.config import SynthesisConfig  # type: ignore
        except ImportError:
            return None
    return SynthesisConfig(
        length_scale=profile["length_scale"],
        noise_scale=profile["noise_scale"],
        noise_w_scale=profile["noise_w_scale"],
        normalize_audio=True,
        volume=1.0,
        sentence_silence=profile["sentence_silence"],
    )


def _synthesize_piper_pcm(text: str, model_path: Path, lang: str = "en") -> tuple[bytes, int]:
    voice = _load_piper_voice(model_path)
    syn_cfg = _build_synthesis_config(lang)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        if hasattr(voice, "synthesize_wav"):
            voice.synthesize_wav(text, wf, syn_config=syn_cfg)
        else:
            voice.synthesize(text, wf)
    buf.seek(0)
    with wave.open(buf, "rb") as rf:
        return rf.readframes(rf.getnframes()), rf.getframerate()


def synthesize_speech(text: str, lang: str = "hi") -> dict[str, Any]:
    ensure_directories()
    clean_text = clean_text_for_tts(text, lang=lang)
    if not clean_text:
        return {"audio_url": None, "engine": "none", "clean_text": "", "browser_tts_fallback": False}

    clip_id = str(uuid.uuid4())
    out_wav = AUDIO_DIR / f"{clip_id}.wav"

    # 1. Try Piper Python API with studio SynthesisConfig + script-aware voice routing
    default_model = _find_piper_model(lang)
    if default_model is not None:
        try:
            prepared_text = _expand_acronyms_for_tts(clean_text, lang)
            segments = _split_script_segments(prepared_text, lang)
            pcm_parts: list[bytes] = []
            sample_rate = 22050
            pause_bytes = b"\x00\x00" * int(sample_rate * 0.18)
            pad_bytes = b"\x00\x00" * int(sample_rate * 0.06)

            for seg_lang, seg_text in segments:
                seg_model = _find_piper_model(seg_lang) or default_model
                pcm, sr = _synthesize_piper_pcm(seg_text, seg_model, lang=seg_lang)
                if pcm:
                    sample_rate = sr
                    if pcm_parts:
                        pcm_parts.append(pause_bytes)
                    pcm_parts.append(pcm)

            if pcm_parts:
                with wave.open(str(out_wav), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sample_rate)
                    wf.writeframes(pad_bytes + b"".join(pcm_parts) + pad_bytes)

                if out_wav.exists() and out_wav.stat().st_size > 44:
                    return {
                        "audio_url": f"/api/audio/{clip_id}.wav",
                        "engine": f"piper-python ({default_model.name})",
                        "clean_text": clean_text,
                        "browser_tts_fallback": False,
                    }
        except Exception:
            out_wav.unlink(missing_ok=True)

        # 2. Try Piper CLI binary
        piper_cli = shutil.which("piper")
        if piper_cli:
            try:
                proc = subprocess.run(
                    [piper_cli, "--model", str(default_model), "--output_file", str(out_wav)],
                    input=clean_text,
                    text=True,
                    capture_output=True,
                    timeout=30,
                    check=False,
                )
                if proc.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 44:
                    return {
                        "audio_url": f"/api/audio/{clip_id}.wav",
                        "engine": f"piper-cli ({default_model.name})",
                        "clean_text": clean_text,
                        "browser_tts_fallback": False,
                    }
            except Exception:
                out_wav.unlink(missing_ok=True)

    # 3. Try local pyttsx3 offline OS speech engine
    try:
        import pyttsx3  # type: ignore

        engine = pyttsx3.init()
        engine.save_to_file(clean_text, str(out_wav))
        engine.runAndWait()
        if out_wav.exists() and out_wav.stat().st_size > 44:
            return {
                "audio_url": f"/api/audio/{clip_id}.wav",
                "engine": "pyttsx3-local",
                "clean_text": clean_text,
                "browser_tts_fallback": False,
            }
    except Exception:
        out_wav.unlink(missing_ok=True)

    # 4. Graceful client-side browser offline SpeechSynthesis fallback
    return {
        "audio_url": None,
        "engine": "browser_tts_fallback",
        "clean_text": clean_text,
        "browser_tts_fallback": True,
    }
