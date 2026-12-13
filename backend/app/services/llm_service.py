from __future__ import annotations

import json
import re
from typing import Any, AsyncIterator

import httpx

from app.config import SUPPORTED_LANGUAGES, settings
from app.services.safety_service import FALLBACK_MESSAGES, build_llm_messages

_STRAY_FOREIGN_SCRIPT_RE = re.compile(r"[\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF\u0400-\u04FF]+")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_BENGALI_RE = re.compile(r"[\u0980-\u09FF]")
_PERSO_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")
_LATIN_WORD_RE = re.compile(r"(?<![A-Za-z])[A-Za-z]{2,}(?![A-Za-z])")
_PAREN_LATIN_GLOSS_RE = re.compile(
    r"\s*\((?!(?:ORS|PHC|KVK|UPI|OTP|CSC|ASHA|PIN|QR|SMS|108|112)\b)[A-Za-z][^()\n]{0,80}\)"
)

_ALLOWED_LATIN_ACRONYMS = {
    "ORS", "PHC", "KVK", "UPI", "OTP", "CSC", "ASHA", "PIN", "QR", "SMS",
    "AI", "PM", "KISAN", "BP", "TB", "Wi", "Fi", "108", "112",
}

_URDU_SLIP_MAP: tuple[tuple[str, str], ...] = (
    ("दर्शاتا", "دکھاتا"),
    ("दर्शाता", "ظاہر کرتا"),
    ("शांत", "پرسکون"),
    ("ध्यान", "توجہ"),
    ("अभ्यास", "مشق"),
    ("समय", "وقت"),
    ("आराम", "آرام"),
)

_URDU_LOAN_MAP: tuple[tuple[str, str], ...] = (
    ("distractions", "توجہ بٹانے والی چیزیں"),
    ("distraction", "خلل"),
    ("disturbing", "پریشان کن"),
    ("planning", "منصوبہ بندی"),
    ("focus", "توجہ"),
)

_HI_LOAN_MAP: tuple[tuple[str, str], ...] = (
    ("distractions", "ध्यान भटकाने वाली चीज़ें"),
    ("distraction", "भटकाव"),
    ("disturbing", "परेशान करने वाली"),
    ("planning", "योजना"),
    ("focus", "ध्यान"),
)

_BN_LOAN_MAP: tuple[tuple[str, str], ...] = (
    ("distractions", "মনোযোগ নষ্টকারী বিষয়"),
    ("distraction", "মনোযোগের ব্যাঘাত"),
    ("disturbing", "বিরক্তিকর"),
    ("planning", "পরিকল্পনা"),
    ("focus", "মনোযোগ"),
)

_LOAN_MAPS_BY_LANG: dict[str, tuple[tuple[str, str], ...]] = {
    "ur": _URDU_LOAN_MAP,
    "hi": _HI_LOAN_MAP,
    "bn": _BN_LOAN_MAP,
}


def _non_acronym_latin_words(text: str) -> list[str]:
    return [w for w in _LATIN_WORD_RE.findall(text) if w.upper() not in _ALLOWED_LATIN_ACRONYMS]


def _strip_non_acronym_latin(text: str) -> str:
    return _LATIN_WORD_RE.sub(
        lambda m: m.group(0) if m.group(0).upper() in _ALLOWED_LATIN_ACRONYMS else "",
        text,
    )


def _sanitize_target_script(text: str, output_lang: str, strip_residual_foreign: bool = False) -> str:
    if not text:
        return text
    if output_lang == "en":
        cleaned = text
        if strip_residual_foreign:
            cleaned = _DEVANAGARI_RE.sub("", cleaned)
            cleaned = _BENGALI_RE.sub("", cleaned)
            cleaned = _PERSO_ARABIC_RE.sub("", cleaned)
        return re.sub(r"[ \t]{2,}", " ", cleaned).strip()

    cleaned = _PAREN_LATIN_GLOSS_RE.sub("", text)
    if output_lang == "ur":
        for src, dst in _URDU_SLIP_MAP:
            cleaned = cleaned.replace(src, dst)
    for src, dst in _LOAN_MAPS_BY_LANG.get(output_lang, ()):
        cleaned = re.sub(rf"\b{re.escape(src)}\b", dst, cleaned, flags=re.IGNORECASE)

    if strip_residual_foreign:
        if output_lang == "ur":
            cleaned = _DEVANAGARI_RE.sub("", cleaned)
            cleaned = _BENGALI_RE.sub("", cleaned)
            cleaned = _strip_non_acronym_latin(cleaned)
        elif output_lang == "hi":
            cleaned = _PERSO_ARABIC_RE.sub("", cleaned)
            cleaned = _BENGALI_RE.sub("", cleaned)
            cleaned = _strip_non_acronym_latin(cleaned)
        elif output_lang == "bn":
            cleaned = _DEVANAGARI_RE.sub("", cleaned)
            cleaned = _PERSO_ARABIC_RE.sub("", cleaned)
            cleaned = _strip_non_acronym_latin(cleaned)

    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([۔،.!؟।])", r"\1", cleaned)
    return cleaned.strip()


def _has_script_violation(text: str, output_lang: str) -> bool:
    if not text:
        return False
    if output_lang == "en":
        return bool(_DEVANAGARI_RE.search(text) or _BENGALI_RE.search(text) or _PERSO_ARABIC_RE.search(text))
    bad_latin = _non_acronym_latin_words(text)
    if output_lang == "ur":
        return bool(_DEVANAGARI_RE.search(text) or _BENGALI_RE.search(text) or bad_latin)
    if output_lang == "hi":
        return bool(_PERSO_ARABIC_RE.search(text) or _BENGALI_RE.search(text) or bad_latin)
    if output_lang == "bn":
        return bool(_DEVANAGARI_RE.search(text) or _PERSO_ARABIC_RE.search(text) or bad_latin)
    return False


def _collect_foreign_words(text: str, output_lang: str) -> list[str]:
    if not text:
        return []
    if output_lang == "en":
        return list(
            dict.fromkeys(
                re.findall(r"[\u0900-\u097F]+", text)
                + re.findall(r"[\u0980-\u09FF]+", text)
                + re.findall(r"[\u0600-\u06FF]+", text)
            )
        )
    words = _non_acronym_latin_words(text)
    if output_lang == "ur":
        words += re.findall(r"[\u0900-\u097F]+", text) + re.findall(r"[\u0980-\u09FF]+", text)
    elif output_lang == "hi":
        words += re.findall(r"[\u0600-\u06FF]+", text) + re.findall(r"[\u0980-\u09FF]+", text)
    elif output_lang == "bn":
        words += re.findall(r"[\u0900-\u097F]+", text) + re.findall(r"[\u0600-\u06FF]+", text)
    return list(dict.fromkeys(words))


def _needs_full_rewrite(text: str, output_lang: str) -> bool:
    """Trigger expensive full-text LLM rewrite only when substantial foreign-script prose leaked."""
    if not text:
        return False
    if output_lang == "en":
        return len(_collect_foreign_words(text, "en")) >= 6
    bad_latin = _non_acronym_latin_words(text)
    if output_lang == "ur":
        deva = re.findall(r"[\u0900-\u097F]+", text)
        beng = re.findall(r"[\u0980-\u09FF]+", text)
        return len(bad_latin) >= 10 or len(deva) >= 6 or len(beng) >= 6
    if output_lang == "hi":
        urdu = re.findall(r"[\u0600-\u06FF]+", text)
        beng = re.findall(r"[\u0980-\u09FF]+", text)
        return len(bad_latin) >= 10 or len(urdu) >= 6 or len(beng) >= 6
    if output_lang == "bn":
        deva = re.findall(r"[\u0900-\u097F]+", text)
        urdu = re.findall(r"[\u0600-\u06FF]+", text)
        return len(bad_latin) >= 10 or len(deva) >= 6 or len(urdu) >= 6
    return False


async def _translate_few_foreign_tokens(
    client: httpx.AsyncClient,
    model_name: str,
    text: str,
    output_lang: str,
) -> str:
    """Fast 1-2s word-level replacement when only a few stray words leaked into a reply."""
    foreign_words = _collect_foreign_words(text, output_lang)
    if not foreign_words:
        return text
    lang_name = SUPPORTED_LANGUAGES.get(output_lang, SUPPORTED_LANGUAGES["en"])["name"]
    sample = foreign_words[:10]
    try:
        resp = await client.post(
            f"{settings.ollama_url}/api/chat",
            json={
                "model": model_name,
                "messages": [
                    {
                        "role": "system",
                        "content": f"Translate each listed word into {lang_name} native script as 'word = translation', one per line. Output only the pairs.",
                    },
                    {"role": "user", "content": "\n".join(sample)},
                ],
                "stream": False,
                "options": {
                    "temperature": 0.05,
                    "num_ctx": 512,
                    "num_predict": 80,
                },
            },
        )
        resp.raise_for_status()
        out = text
        for line in resp.json().get("message", {}).get("content", "").splitlines():
            if "=" not in line:
                continue
            src, dst = (part.strip(" -*•") for part in line.split("=", 1))
            if src and dst and not _has_script_violation(dst, output_lang):
                out = re.sub(re.escape(src), dst, out, flags=re.IGNORECASE)
        return _sanitize_target_script(out, output_lang, strip_residual_foreign=True)
    except Exception:
        return _sanitize_target_script(text, output_lang, strip_residual_foreign=True)


async def _rewrite_to_pure_script(
    client: httpx.AsyncClient,
    model_name: str,
    text: str,
    output_lang: str,
) -> str:
    cleaned_source = _sanitize_target_script(text, output_lang, strip_residual_foreign=False)
    prompts = {
        "ur": (
            "مندرجہ ذیل مکمل تحریر کو صرف اور صرف خالص اردو رسم الخط میں لکھیں۔ "
            "تمام انگریزی الفاظ اور دیوناگری الفاظ کا اردو میں ترجمہ کریں اور صرف خالص اردو تحریر دیں:\n\n"
        ),
        "hi": (
            "नीचे दिए गए पूरे पाठ को केवल शुद्ध देवनागरी हिंदी में लिखें। "
            "सभी अंग्रेज़ी या अन्य लिपि के शब्दों को शुद्ध देवनागरी हिंदी में बदलें:\n\n"
        ),
        "bn": (
            "নিচের সম্পূর্ণ লেখাটি শুধুমাত্র শুদ্ধ বাংলা হরফে রূপান্তর করুন। "
            "সব ইংরেজি বা অন্য লিপির শব্দ বাংলায় লিখুন:\n\n"
        ),
        "en": (
            "Rewrite the entire text below in clear, natural English only. "
            "Translate any non-English words cleanly into English and output only the rewritten text:\n\n"
        ),
    }
    sys_msgs = {
        "ur": "آپ صرف خالص اردو رسم الخط میں تحریر واپس کرتے ہیں۔ کوئی انگریزی یا دیوناگری لفظ نہ لکھیں۔",
        "hi": "आप केवल शुद्ध देवनागरी हिंदी पाठ वापस करते हैं।",
        "bn": "আপনি শুধুমাত্র শুদ্ধ বাংলা হরফে উত্তর দেন।",
        "en": "Output ONLY clean English text.",
    }
    instruction = prompts.get(output_lang)
    if not instruction:
        return cleaned_source

    try:
        resp = await client.post(
            f"{settings.ollama_url}/api/chat",
            json={
                "model": model_name,
                "messages": [
                    {"role": "system", "content": sys_msgs.get(output_lang, "")},
                    {"role": "user", "content": instruction + cleaned_source},
                ],
                "stream": False,
                "options": {
                    "temperature": 0.05,
                    "top_p": 0.9,
                    "repeat_penalty": 1.15,
                    "num_ctx": 2048,
                    "num_predict": 768,
                },
            },
        )
        resp.raise_for_status()
        rewritten = _STRAY_FOREIGN_SCRIPT_RE.sub("", resp.json().get("message", {}).get("content", "")).strip()
        if rewritten and len(rewritten) >= max(12, len(cleaned_source) // 4):
            return _sanitize_target_script(rewritten, output_lang, strip_residual_foreign=True)
    except Exception:
        pass
    return _sanitize_target_script(cleaned_source, output_lang, strip_residual_foreign=True)


async def check_ollama_status() -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(f"{settings.ollama_url}/api/tags")
            resp.raise_for_status()
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            target_model = settings.preset.ollama_model
            model_ready = any(
                m == target_model or m.startswith(f"{target_model}:") or target_model in m
                for m in models
            )
            return {
                "running": True,
                "models": models,
                "target_model": target_model,
                "target_model_ready": model_ready,
            }
    except Exception as exc:
        return {
            "running": False,
            "models": [],
            "target_model": settings.preset.ollama_model,
            "target_model_ready": False,
            "error": str(exc),
        }


def _format_micro_card_response(
    rag_hits: list[dict[str, Any]],
    domain: str,
    output_lang: str,
    note_prefix: str = "",
) -> str:
    if not rag_hits:
        dom_key = domain if domain in FALLBACK_MESSAGES else "edu"
        base_msg = FALLBACK_MESSAGES[dom_key].get(output_lang, FALLBACK_MESSAGES[dom_key]["en"])
        if dom_key == "edu":
            no_card = {
                "hi": "यह विषय मेरी ऑफ़लाइन लाइब्रेरी में उपलब्ध नहीं है। इसे 'Waiting Box' में सहेज लिया गया है ताकि इंटरनेट मिलने पर जोड़ा जा सके।",
                "en": "This topic is not yet in the offline library. It has been saved to the Waiting Box for future pack updates.",
                "bn": "এই বিষয়টি এখনও অফলাইন লাইব্রেরিতে নেই। ভবিষ্যতের আপডেটের জন্য এটি 'Waiting Box'-এ সংরক্ষণ করা হয়েছে।",
                "ur": "یہ موضوع ابھی آف لائن لائبریری میں موجود نہیں ہے۔ مستقبل کی اپ ڈیٹ کے لیے اسے 'Waiting Box' میں محفوظ کر لیا گیا ہے۔",
            }
            return no_card.get(output_lang, no_card["en"])
        return base_msg

    top = rag_hits[0]
    lines = []
    if note_prefix:
        lines.append(note_prefix)
    lines.append(f"**{top['title']}**")
    for hit in rag_hits[:2]:
        lines.append(f"- {hit['chunk_text']}")
    lines.append(f"\n_Source: {top['source_name']}_")
    return "\n".join(lines)


async def generate_response_stream(
    query: str,
    domain: str,
    input_lang: str,
    output_lang: str,
    rag_result: dict[str, Any],
    safety_alert: dict[str, Any] | None,
) -> AsyncIterator[dict[str, Any]]:
    hits = rag_result.get("hits", [])
    grounded = rag_result.get("grounded", False)

    # Profile B (Micro No-LLM): instant deterministic verified card mode
    if not settings.preset.use_llm:
        text = _format_micro_card_response(hits, domain, output_lang)
        yield {"type": "token", "delta": text, "engine_mode": "micro_card"}
        yield {"type": "done", "full_text": text, "engine_mode": "micro_card"}
        return

    if domain == "health":
        system_prompt_mode = "health"
    elif domain == "agri":
        system_prompt_mode = "agri"
    else:
        system_prompt_mode = domain

    # High-stakes healthcare missing-context safety gate before LLM call
    if not grounded and system_prompt_mode == "health":
        text = FALLBACK_MESSAGES["health"].get(output_lang, FALLBACK_MESSAGES["health"]["en"])
        yield {"type": "token", "delta": text, "engine_mode": "safety_fallback"}
        yield {"type": "done", "full_text": text, "engine_mode": "safety_fallback"}
        return

    messages = build_llm_messages(
        query=query,
        domain=domain,
        input_lang=input_lang,
        output_lang=output_lang,
        rag_hits=hits,
        safety_alert=safety_alert,
    )
    model_name = settings.preset.ollama_model
    collected: list[str] = []

    if not grounded and system_prompt_mode == "agri":
        prefix = FALLBACK_MESSAGES["agri"].get(output_lang, FALLBACK_MESSAGES["agri"]["en"]) + "\n\n"
        collected.append(prefix)
        yield {"type": "token", "delta": prefix, "engine_mode": "llm_fallback"}

    try:
        timeout = httpx.Timeout(connect=3.0, read=90.0, write=10.0, pool=5.0)
        # Raise primary token budget and auto-continue on length cutoffs so replies finish completely.
        pass_budgets = (768, 384, 384)
        async with httpx.AsyncClient(timeout=timeout) as client:
            for pass_idx, num_predict in enumerate(pass_budgets):
                req_messages = (
                    messages
                    if pass_idx == 0
                    else [*messages, {"role": "assistant", "content": "".join(collected)}]
                )
                done_reason = ""
                pass_tokens = 0
                async with client.stream(
                    "POST",
                    f"{settings.ollama_url}/api/chat",
                    json={
                        "model": model_name,
                        "messages": req_messages,
                        "stream": True,
                        "keep_alive": "30m",
                        "options": {
                            "temperature": 0.25,
                            "top_p": 0.9,
                            "repeat_penalty": 1.2,
                            "num_ctx": 2048,
                            "num_predict": num_predict,
                        },
                    },
                ) as resp:
                    resp.raise_for_status()
                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        chunk = json.loads(line)
                        delta = chunk.get("message", {}).get("content", "")
                        if delta:
                            delta = _STRAY_FOREIGN_SCRIPT_RE.sub("", delta)
                        if delta:
                            collected.append(delta)
                            pass_tokens += len(delta)
                            yield {"type": "token", "delta": delta, "engine_mode": "ollama"}
                        if chunk.get("done"):
                            done_reason = chunk.get("done_reason", "")
                            break

                if done_reason != "length" or pass_tokens == 0:
                    break

            full_text = _sanitize_target_script("".join(collected).strip(), output_lang, strip_residual_foreign=False)
            if _needs_full_rewrite(full_text, output_lang):
                full_text = await _rewrite_to_pure_script(client, model_name, full_text, output_lang)
            elif _has_script_violation(full_text, output_lang):
                full_text = await _translate_few_foreign_tokens(client, model_name, full_text, output_lang)

        yield {"type": "done", "full_text": full_text, "engine_mode": "ollama"}
    except Exception:
        # Graceful degradation: if Ollama isn't running or model isn't pulled yet, serve verified local cards cleanly!
        out_name = SUPPORTED_LANGUAGES.get(output_lang, SUPPORTED_LANGUAGES["en"])["native"]
        hint = f"_(Local Ollama model `{model_name}` not running — showing verified offline guide; target output: {out_name})_\n\n"
        fallback_text = _format_micro_card_response(hits, domain, output_lang, note_prefix=hint if hits else "")
        if not hits and domain not in {"health", "agri"}:
            fallback_text = (
                f"{hint}"
                f"To enable open-ended AI answers and cross-translation in {out_name}, start Ollama and run: "
                f"`ollama pull {model_name}`."
            )
        yield {"type": "token", "delta": fallback_text, "engine_mode": "offline_card_fallback"}
        yield {"type": "done", "full_text": fallback_text, "engine_mode": "offline_card_fallback"}
