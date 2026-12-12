from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from app.config import KB_DIR, settings
from app.db.database import db_session
from app.db.repositories import upsert_kb_document

_FTS_STRIP_RE = re.compile(r"[^\w\u0900-\u097F\u0980-\u09FF\u0600-\u06FF]+", re.UNICODE)

STOPWORDS: set[str] = {
    # English
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "to", "of", "in", "on", "at",
    "for", "with", "and", "or", "not", "no", "do", "does", "did", "can", "could", "should",
    "would", "how", "what", "why", "when", "where", "who", "which", "i", "me", "my", "you",
    "your", "it", "this", "that", "from", "by", "about", "have", "has", "had",
    "give", "get", "got", "make", "made", "making", "prepare", "preparing", "idea", "ideas",
    "unique", "good", "best", "easy", "simple", "way", "ways", "tell", "please", "help",
    "know", "want", "need", "use", "using", "used", "thing", "things", "something",
    "anything", "day", "days", "coming", "going", "time", "some", "more",
    # Hindi
    "है", "हैं", "था", "थे", "थी", "हो", "हूँ", "में", "पर", "से", "को", "का", "की", "के",
    "और", "या", "नहीं", "न", "क्या", "कैसे", "क्यों", "कब", "कहाँ", "कौन", "किस", "कुछ",
    "मैं", "मुझे", "मेरा", "मेरी", "आप", "हम", "तुम", "यह", "वह", "इस", "उस", "कहा", "कह",
    "कर", "करें", "करना", "करू", "करूँ", "करने", "लिए", "चाहिए", "चाही", "लग", "लगा", "रहा",
    "रही", "रहे", "गया", "एक", "पा", "सकते", "सकता", "सकती", "सुन", "बता", "बताओ", "बताएं",
    "बताइए", "बनाएं", "बनाने", "तरीका", "तरीके", "आसान",
    # Bengali
    "কি", "কী", "কেন", "কবে", "কোথায়", "কে", "কিভাবে", "কীভাবে", "হয়", "হয়ে", "হবে", "হচ্ছে",
    "আছে", "নেই", "না", "আমি", "আমার", "তুমি", "আপনি", "এটা", "ওটা", "এই", "সেই", "এবং", "বা",
    "থেকে", "জন্য", "সাথে", "করা", "করব", "করতে", "করার", "পারি", "পারে", "বলে", "বলুন", "বলো",
    "একটি", "সহজ", "উপায়", "বানাব",
    # Urdu
    "ہے", "ہیں", "تھا", "تھے", "تھی", "ہو", "ہوں", "میں", "پر", "سے", "کو", "کا", "کی", "کے",
    "اور", "یا", "نہیں", "نہ", "کیا", "کیسے", "کیوں", "کب", "کہاں", "کون", "کوئی", "کچھ", "مجھے",
    "میرا", "میری", "آپ", "ہم", "یہ", "وہ", "اس", "کر", "کریں", "کرنا", "کرنے", "کروں", "چاہیے",
    "ایک", "لیے", "بتائیں", "بنانے", "بنانا", "طریقے", "طریقہ", "آسان", "بہتر", "بھی", "ہوتا", "ہوتی",
}


def _extract_content_tokens(text: str) -> list[str]:
    raw_tokens = [t.strip() for t in _FTS_STRIP_RE.split(text) if len(t.strip()) >= 2]
    filtered = [t for t in raw_tokens if t.lower() not in STOPWORDS]
    return list(dict.fromkeys(filtered))


def _compute_hash(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def ingest_kb_records(records: list[dict[str, Any]], db_path: Path | None = None) -> dict[str, int]:
    inserted_or_updated = 0
    skipped = 0
    for rec in records:
        chunks = [
            {"text": c, "keywords": rec.get("keywords", "")}
            for c in rec.get("chunks", [])
            if isinstance(c, str) and c.strip()
        ]
        if not chunks:
            continue
        content_hash = _compute_hash(
            {
                "title": rec["title"],
                "source_name": rec["source_name"],
                "version": rec.get("version", "1.0.0"),
                "keywords": rec.get("keywords", ""),
                "chunks": chunks,
            }
        )
        changed = upsert_kb_document(
            doc_key=rec["doc_key"],
            domain=rec["domain"],
            language=rec["language"],
            title=rec["title"],
            source_name=rec["source_name"],
            version=rec.get("version", "1.0.0"),
            content_hash=content_hash,
            chunks=chunks,
            db_path=db_path,
        )
        if changed:
            inserted_or_updated += 1
        else:
            skipped += 1
    return {"updated": inserted_or_updated, "skipped": skipped}


def ingest_kb_directory(kb_dir: Path | None = None, db_path: Path | None = None) -> dict[str, int]:
    root = kb_dir or KB_DIR
    totals = {"updated": 0, "skipped": 0}
    if not root.exists():
        return totals
    for json_file in sorted(root.rglob("*.json")):
        if json_file.name == "kb_manifest.json":
            continue
        with json_file.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list):
            res = ingest_kb_records(data, db_path=db_path)
            totals["updated"] += res["updated"]
            totals["skipped"] += res["skipped"]
    return totals


def _build_fts_query(query: str) -> str:
    tokens = _extract_content_tokens(query)
    if not tokens:
        return ""
    return " OR ".join(f'"{tok}"' for tok in tokens[:16])


def retrieve_context(
    query: str,
    domain: str = "general",
    preferred_lang: str = "hi",
    top_k: int = 4,
    db_path: Path | None = None,
) -> dict[str, Any]:
    fts_query = _build_fts_query(query)
    if not fts_query:
        return {"hits": [], "grounded": False, "top_score": 0.0}

    sql = """
        SELECT
            c.id,
            c.doc_id,
            c.domain,
            c.language,
            c.title,
            c.source_name,
            c.chunk_text,
            c.keywords,
            bm25(kb_chunks_fts, 1.0, 2.0, 1.8, 0.5, 0.5) AS rank_score
        FROM kb_chunks_fts
        JOIN kb_chunks c ON kb_chunks_fts.rowid = c.id
        WHERE kb_chunks_fts MATCH ?
    """
    params: list[Any] = [fts_query]
    if domain in {"agri", "health", "edu"}:
        sql += " AND c.domain = ?"
        params.append(domain)

    sql += " ORDER BY rank_score ASC LIMIT ?"
    params.append(top_k * 3)

    with db_session(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()

    if not rows and domain in {"agri", "health", "edu"}:
        fallback_sql = """
            SELECT
                c.id, c.doc_id, c.domain, c.language, c.title, c.source_name, c.chunk_text, c.keywords,
                bm25(kb_chunks_fts, 1.0, 2.0, 1.8, 0.5, 0.5) AS rank_score
            FROM kb_chunks_fts
            JOIN kb_chunks c ON kb_chunks_fts.rowid = c.id
            WHERE kb_chunks_fts MATCH ?
            ORDER BY rank_score ASC
            LIMIT ?
        """
        with db_session(db_path) as conn:
            rows = conn.execute(fallback_sql, (fts_query, top_k * 2)).fetchall()

    query_tokens = [t.lower() for t in _extract_content_tokens(query)]
    if not query_tokens:
        return {"hits": [], "grounded": False, "top_score": 0.0}

    scored: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        raw_bm25 = abs(float(item["rank_score"]))
        title_kw_tokens = {t.lower() for t in _extract_content_tokens(f"{item['title']} {item['keywords']}")}
        chunk_tokens = {t.lower() for t in _extract_content_tokens(item["chunk_text"])}
        all_doc_tokens = title_kw_tokens | chunk_tokens

        overlap = sum(1 for tok in query_tokens if tok in all_doc_tokens)
        title_kw_hits = sum(1 for tok in query_tokens if tok in title_kw_tokens)
        if overlap == 0:
            continue

        overlap_ratio = overlap / max(1, len(query_tokens))
        # Require meaningful exact-token keyword/content overlap before applying language or domain bonuses.
        if overlap_ratio < 0.20 and title_kw_hits == 0:
            continue

        lang_bonus = 0.10 if item["language"] == preferred_lang else 0.0
        domain_bonus = 0.08 if item["domain"] == domain else 0.0
        title_bonus = 0.12 if title_kw_hits > 0 else 0.0
        confidence = min(
            1.0,
            round(0.22 * min(1.0, raw_bm25 / 8.0) + 0.55 * overlap_ratio + title_bonus + lang_bonus + domain_bonus, 3),
        )
        item["score"] = confidence
        scored.append(item)

    scored.sort(key=lambda x: x["score"], reverse=True)
    top_score = scored[0]["score"] if scored else 0.0
    min_threshold = max(settings.rag_min_score, 0.35)
    grounded = bool(scored and top_score >= min_threshold)
    cutoff = max(min_threshold, round(top_score * 0.65, 3))
    top_hits = [h for h in scored if h["score"] >= cutoff][: min(top_k, 2)]

    return {
        "hits": top_hits if grounded else [],
        "grounded": grounded,
        "top_score": top_score,
    }
