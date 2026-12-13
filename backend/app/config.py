from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

StorageProfile = Literal["light", "micro", "full"]
SupportedLang = Literal["hi", "en", "bn", "ur"]
DomainType = Literal["agri", "health", "edu", "translate", "general"]
SyncMode = Literal["auto", "manual", "paused"]

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.getenv("APNASATHI_DATA_DIR", BASE_DIR / "data"))
MODELS_DIR = Path(os.getenv("APNASATHI_MODELS_DIR", BASE_DIR / "models"))
KB_DIR = Path(os.getenv("APNASATHI_KB_DIR", BASE_DIR / "knowledge_base"))
AUDIO_DIR = DATA_DIR / "audio"
DB_PATH = Path(os.getenv("APNASATHI_DB_PATH", DATA_DIR / "assistant.db"))

SUPPORTED_LANGUAGES: dict[str, dict[str, str]] = {
    "hi": {"name": "Hindi", "native": "हिन्दी", "dir": "ltr", "piper_voice": "hi_IN-rohan-medium"},
    "en": {"name": "English", "native": "English", "dir": "ltr", "piper_voice": "en_US-lessac-medium"},
    "bn": {"name": "Bengali", "native": "বাংলা", "dir": "ltr", "piper_voice": "bn_BD-google-medium"},
    "ur": {"name": "Urdu", "native": "اردو", "dir": "rtl", "piper_voice": "ur_PK-fasih-medium"},
}


@dataclass
class ProfilePreset:
    id: StorageProfile
    label: str
    footprint_label: str
    use_llm: bool
    ollama_model: str
    use_embeddings: bool
    embedding_model: str
    whisper_model: str


PROFILE_PRESETS: dict[StorageProfile, ProfilePreset] = {
    "light": ProfilePreset(
        id="light",
        label="Profile A: Light Standalone",
        footprint_label="~4.2 GB (Gemma3-4B + Turbo STT)",
        use_llm=True,
        ollama_model=os.getenv("OLLAMA_MODEL", "gemma3:4b"),
        use_embeddings=False,
        embedding_model="",
        whisper_model=os.getenv("WHISPER_MODEL", "turbo"),
    ),
    "micro": ProfilePreset(
        id="micro",
        label="Profile B: Micro (No-LLM)",
        footprint_label="~80 - 120 MB",
        use_llm=False,
        ollama_model="",
        use_embeddings=False,
        embedding_model="",
        whisper_model="base",
    ),
    "full": ProfilePreset(
        id="full",
        label="Profile C: Full Laptop",
        footprint_label="~6 GB",
        use_llm=True,
        ollama_model=os.getenv("OLLAMA_FULL_MODEL", "qwen2.5:7b"),
        use_embeddings=True,
        embedding_model=os.getenv("OLLAMA_EMBED_MODEL", "bge-m3"),
        whisper_model=os.getenv("WHISPER_FULL_MODEL", "turbo"),
    ),
}


@dataclass
class AppSettings:
    profile: StorageProfile = os.getenv("APNASATHI_PROFILE", "light")  # type: ignore[assignment]
    ollama_url: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    sync_server_url: str = os.getenv("APNASATHI_SYNC_URL", "http://127.0.0.1:8787")
    sync_mode: SyncMode = os.getenv("APNASATHI_SYNC_MODE", "manual")  # type: ignore[assignment]
    rag_min_score: float = float(os.getenv("APNASATHI_RAG_MIN_SCORE", "0.25"))
    stt_backend: str = os.getenv("APNASATHI_STT_BACKEND", "auto")
    tts_backend: str = os.getenv("APNASATHI_TTS_BACKEND", "auto")

    @property
    def preset(self) -> ProfilePreset:
        return PROFILE_PRESETS.get(self.profile, PROFILE_PRESETS["light"])


settings = AppSettings()


def ensure_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    (MODELS_DIR / "piper").mkdir(parents=True, exist_ok=True)
    (MODELS_DIR / "whisper").mkdir(parents=True, exist_ok=True)
