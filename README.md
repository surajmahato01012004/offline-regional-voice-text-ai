# Offline Regional Voice & Text AI

**Offline Regional Voice & Text AI** is an offline-first, voice-and-text Edge AI assistant supporting **Hindi (`hi`), English (`en`), Bengali (`bn`), and Urdu (`ur`)** with **cross-language translation** and a **built-in 4-language on-screen keyboard**, built for zero-internet / zero-Wi-Fi environments across **Agriculture, Healthcare & First-Aid, Education, and Everyday Q&A**.

## Key Features
- **Zero-Internet Voice & Text (`hi`, `en`, `bn`, `ur`):** Local `faster-whisper` (`large-v3-turbo`) speech-to-text, `gemma3:4b` local LLM via Ollama, SQLite `FTS5` offline RAG, and studio-tuned Piper ONNX speech synthesis (`hi_IN`, `en_US`, `bn_BD`, `ur_PK`).
- **Built-In 4-Language On-Screen Keyboard:** Tap the keyboard icon next to the input box (or **Fix words** on any voice transcript) to pop up an interactive **हिन्दी**, **বাংলা**, **اردو**, or **English** keyboard—even on English-only laptops.
- **Safety & Offline Sync:** Deterministic medical red-flag triage (`108`/`112`), strict pure-script enforcement, automatic `Waiting Box` (`sync_outbox`) logging, and 1-click feedback export.

---

## GitHub + 1-Click Updates for Friends

### 1. Push This Project to Your GitHub (One-Time)
1. Create a new empty repository on GitHub (e.g., `offline-regional-voice-text-ai`).
2. In this folder, link your repo and push:
   ```powershell
   git remote add origin https://github.com/YOUR_USERNAME/offline-regional-voice-text-ai.git
   git push -u origin main
   ```
   *(Heavy `models/` and `data/` folders are excluded automatically by `.gitignore`, while the pre-built `frontend/dist` is included so friends don't need Node.js.)*

### 2. How Your Friends Install & Test (One-Time Setup)
1. Install [Git](https://git-scm.com/downloads), [Python 3.11+](https://www.python.org/downloads/), and [Ollama](https://ollama.com).
2. Clone your repo:
   ```powershell
   git clone https://github.com/YOUR_USERNAME/offline-regional-voice-text-ai.git
   cd offline-regional-voice-text-ai
   ```
3. Install Python dependencies and models once:
   ```powershell
   cd backend
   python -m pip install -r requirements.txt
   ollama pull gemma3:4b
   python scripts\setup_models.py
   ```
   *(Or copy your `backend\models\` folder via USB/Drive into their `backend\models\` so they skip downloading voice/Whisper models.)*
4. Double-click **`start_offline_ai.bat`** — it starts Ollama + the local server (`http://127.0.0.1:8000`) and opens the app in their browser. Works 100% offline with Wi-Fi turned off!

### 3. Automatic Updates Whenever You & I Make Changes
- **You:** After we make edits, double-click **`push_updates.bat`** (rebuilds `frontend\dist`, commits, and pushes to GitHub).
- **Your Friends:** Double-click **`update_app.bat`** — it runs `git pull`, updates Python packages if needed, and immediately launches the updated app!

### 4. How Friends Send Feedback Back
1. While testing, friends tap **Thumbs Up / Thumbs Down** under replies.
2. When done testing, they open **Settings** -> **Download Feedback Report** to save `offline-ai-feedback-report.json` and send it back to you.

---

## Developer Quick Start

### Run Backend Tests
```powershell
cd backend
python -m pytest tests\test_apnasathi.py -v -p no:cacheprovider
```

### Rebuild Frontend Production Bundle
```powershell
cd frontend
npm install
npm run build
```
