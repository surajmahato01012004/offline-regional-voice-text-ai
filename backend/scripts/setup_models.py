"""Helper script to pre-download offline Profile A models (Ollama, Piper ONNX voices, Whisper).

Run once while connected to internet, or copy the generated `models/` directory via USB/SD card.
"""
from __future__ import annotations

import shutil
import subprocess
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
PIPER_DIR = BASE_DIR / "models" / "piper"

PIPER_VOICE_URLS = {
    "hi_IN-rohan-medium": (
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx.json",
    ),
    "en_US-lessac-medium": (
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
    ),
    "bn_BD-google-medium": (
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/bn/bn_BD/google/medium/bn_BD-google-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/bn/bn_BD/google/medium/bn_BD-google-medium.onnx.json",
    ),
    "ur_PK-fasih-medium": (
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/ur/ur_PK/fasih/medium/ur_PK-fasih-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/ur/ur_PK/fasih/medium/ur_PK-fasih-medium.onnx.json",
    ),
}


def download_piper_voices() -> None:
    PIPER_DIR.mkdir(parents=True, exist_ok=True)
    for name, (onnx_url, json_url) in PIPER_VOICE_URLS.items():
        onnx_dst = PIPER_DIR / f"{name}.onnx"
        json_dst = PIPER_DIR / f"{name}.onnx.json"
        if not onnx_dst.exists():
            print(f"Downloading {name}.onnx ...")
            urllib.request.urlretrieve(onnx_url, onnx_dst)
        if not json_dst.exists():
            print(f"Downloading {name}.onnx.json ...")
            urllib.request.urlretrieve(json_url, json_dst)
    print("Piper ONNX voices ready in:", PIPER_DIR)


def pull_ollama_model(model: str = "gemma3:4b") -> None:
    ollama_bin = shutil.which("ollama")
    if not ollama_bin:
        print("Ollama CLI not found on PATH. Install Ollama from https://ollama.com and run: ollama pull", model)
        return
    print(f"Pulling Ollama model: {model} ...")
    subprocess.run([ollama_bin, "pull", model], check=False)


def download_whisper_model(model_size: str = "turbo") -> None:
    whisper_dir = BASE_DIR / "models" / "whisper"
    whisper_dir.mkdir(parents=True, exist_ok=True)
    if (whisper_dir / "turbo-local" / "model.bin").exists():
        print("Whisper turbo-local already present in:", whisper_dir / "turbo-local")
        return
    try:
        from faster_whisper import WhisperModel

        print(f"Downloading offline Whisper '{model_size}' voice model (~1.6 GB) ...")
        WhisperModel(model_size, device="cpu", compute_type="int8", download_root=str(whisper_dir))
        print("Whisper model ready in:", whisper_dir)
    except Exception as exc:
        print(f"Could not download Whisper model automatically: {exc}")


if __name__ == "__main__":
    pull_ollama_model()
    download_piper_voices()
    download_whisper_model()
