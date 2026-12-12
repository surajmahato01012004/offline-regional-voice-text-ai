from __future__ import annotations

from typing import Any

from app.config import SUPPORTED_LANGUAGES

EMERGENCY_PATTERNS: list[str] = [
    # English
    "snakebite", "snake bite", "chest pain", "can't breathe", "cannot breathe",
    "breathing difficulty", "unconscious", "fainted", "heavy bleeding", "severe bleeding",
    "seizure", "convulsion", "poison", "burn", "repeated vomiting", "blood in stool",
    # Hindi
    "सांप", "साँप", "सीने में दर्द", "छाती में दर्द", "सांस", "साँस", "बेहोश",
    "खून बह", "रक्तस्राव", "दौरा", "ज़हर", "जहर", "लगातार उल्टी", "मल में खून",
    # Bengali
    "সাপ", "সাপে", "বুকে ব্যথা", "শ্বাসকষ্ট", "শ্বাস", "অজ্ঞান", "রক্তপাত",
    "খিঁচুনি", "বিষ", "বারবার বমি", "মলের সাথে রক্ত",
    # Urdu
    "سانپ", "سینے میں درد", "سانس", "بے ہوش", "بےہوش", "خون بہنا",
    "دورہ", "زہر", "مسلسل قے", "پاخانے میں خون",
]

EMERGENCY_MESSAGES: dict[str, dict[str, Any]] = {
    "hi": {
        "severity": "urgent",
        "title": "आपातकालीन स्वास्थ्य चेतावनी (108 / 112 पर कॉल करें)",
        "message": "आपके लक्षण गंभीर हो सकते हैं। कृपया देरी न करें—तुरंत नजदीकी प्राथमिक स्वास्थ्य केंद्र (PHC), अस्पताल या आशा (ASHA) कार्यकर्ता से संपर्क करें, या एम्बुलेंस के लिए 108 / 112 पर कॉल करें।",
        "helplines": ["108", "112"],
    },
    "en": {
        "severity": "urgent",
        "title": "Urgent Health Alert (Call 108 / 112)",
        "message": "These symptoms may be an emergency. Do not delay—seek care immediately at your nearest Primary Health Centre (PHC), hospital, or ASHA worker, or call 108 / 112.",
        "helplines": ["108", "112"],
    },
    "bn": {
        "severity": "urgent",
        "title": "জরুরি স্বাস্থ্য সতর্কতা (১০৮ / ১১২-এ কল করুন)",
        "message": "এই লক্ষণগুলি গুরুতর হতে পারে। দেরি না করে অবিলম্বে নিকটবর্তী প্রাথমিক স্বাস্থ্য কেন্দ্র (PHC), হাসপাতাল বা আশা (ASHA) কর্মীর সাহায্য নিন, অথবা অ্যাম্বুলেন্সের জন্য ১০৮ / ১১২-এ কল করুন।",
        "helplines": ["108", "112"],
    },
    "ur": {
        "severity": "urgent",
        "title": "فوری طبی انتباہ (108 / 112 پر کال کریں)",
        "message": "یہ علامات سنگین ہو سکتی ہیں۔ دیر نہ کریں—فوری طور پر قریبی بنیادی صحت مرکز (PHC)، ہسپتال یا آشا (ASHA) کارکن سے رابطہ کریں، یا ایمبولینس کے لیے 108 / 112 پر کال کریں۔",
        "helplines": ["108", "112"],
    },
}

FALLBACK_MESSAGES: dict[str, dict[str, str]] = {
    "health": {
        "hi": "मेरे पास इस विषय पर सत्यापित स्थानीय स्वास्थ्य मार्गदर्शिका उपलब्ध नहीं है। सुरक्षित रहने के लिए मैं दवा या निदान का अनुमान नहीं लगा सकता। कृपया नजदीकी स्वास्थ्य केंद्र (PHC) या आशा कार्यकर्ता से सलाह लें (आपातकाल में 108/112 पर कॉल करें)।",
        "en": "I do not have a verified local healthcare guide for this specific topic. For your safety, I will not guess a diagnosis or medicine dosage. Please consult your nearest Primary Health Centre (PHC) or ASHA worker (call 108/112 in an emergency).",
        "bn": "এই বিষয়ে আমার কাছে যাচাইকৃত স্থানীয় স্বাস্থ্য নির্দেশিকা নেই। আপনার নিরাপত্তার জন্য আমি ওষুধ বা রোগ নির্ণয়ের অনুমান করব না। অনুগ্রহ করে নিকটবর্তী স্বাস্থ্য কেন্দ্র (PHC) বা আশা কর্মীর সাথে পরামর্শ করুন (জরুরি অবস্থায় ১০৮/১১২-এ কল করুন)।",
        "ur": "اس موضوع پر میرے پاس تصدیق شدہ مقامی طبی رہنمائی موجود نہیں ہے۔ آپ کی حفاظت کے لیے میں دوا یا تشخیص کا اندازہ نہیں لگاؤں گا۔ براہِ کرم قریبی صحت مرکز (PHC) یا آشا کارکن سے مشورہ کریں (ہنگامی صورت میں 108/112 پر کال کریں)۔",
    },
    "agri": {
        "hi": "इस विशिष्ट फसल या कीट पर मेरी ऑफ़लाइन लाइब्रेरी में सत्यापित स्थानीय गाइड नहीं मिली। सुरक्षित शुरुआती कदम: पत्तियों के निचले हिस्से और मिट्टी की नमी की जांच करें, और प्रभावित पौधों को अलग रखें। किसी भी खाद या कीटनाशक की मात्रा के लिए नजदीकी कृषि विज्ञान केंद्र (KVK) से सलाह लें।",
        "en": "I could not find a verified local guide for this specific crop or pest in the offline library. Safe first steps: check soil moisture and inspect the underside of leaves, and avoid guessing chemical dosages. Please consult your nearest Krishi Vigyan Kendra (KVK) for exact treatment.",
        "bn": "আমার অফলাইন লাইব্রেরিতে এই নির্দিষ্ট ফসল বা রোগ সম্পর্কে যাচাইকৃত স্থানীয় গাইড পাওয়া যায়নি। নিরাপদ প্রাথমিক পদক্ষেপ: মাটির আর্দ্রতা ও পাতার নিচের দিক পরীক্ষা করুন এবং অনুমান করে রাসায়নিক সার বা কীটনাশক দেবেন না। সঠিক পরামর্শের জন্য নিকটবর্তী কৃষি বিজ্ঞান কেন্দ্রে (KVK) যোগাযোগ করুন।",
        "ur": "آف لائن لائبریری میں اس مخصوص فصل یا بیماری کے بارے میں تصدیق شدہ مقامی گائیڈ نہیں ملی۔ محفوظ ابتدائی قدم: مٹی کی نمی اور پتوں کی نچلی سطح کا معائنہ کریں، اور اندازے سے کیمیکل یا کھاد کی مقدار نہ ڈالیں۔ درست مشورے کے لیے قریبی زرعی مرکز (KVK) سے رابطہ کریں۔",
    },
    "edu": {
        "hi": "यह विषय स्थानीय गाइड में नहीं मिला, इसलिए मैं सामान्य ज्ञान के आधार पर सरल उत्तर दे रहा हूँ।",
        "en": "This topic was not in the local offline guide, so here is a general explanation.",
        "bn": "এই বিষয়টি স্থানীয় গাইডে পাওয়া যায়নি, তাই সাধারণ জ্ঞানের ভিত্তিতে সহজ উত্তর দেওয়া হচ্ছে।",
        "ur": "یہ موضوع مقامی گائیڈ میں نہیں ملا، اس لیے عام معلومات کی بنیاد پر سادہ جواب دیا جا رہا ہے۔",
    },
}


def detect_medical_red_flag(text: str, output_lang: str) -> dict[str, Any] | None:
    lowered = text.lower()
    if any(pattern in lowered for pattern in EMERGENCY_PATTERNS):
        return EMERGENCY_MESSAGES.get(output_lang, EMERGENCY_MESSAGES["en"])
    return None


def build_llm_messages(
    query: str,
    domain: str,
    input_lang: str,
    output_lang: str,
    rag_hits: list[dict[str, Any]],
    safety_alert: dict[str, Any] | None,
) -> list[dict[str, str]]:
    in_meta = SUPPORTED_LANGUAGES.get(input_lang, SUPPORTED_LANGUAGES["en"])
    out_meta = SUPPORTED_LANGUAGES.get(output_lang, SUPPORTED_LANGUAGES["en"])

    script_rules = {
        "hi": (
            "Write 100% in Devanagari Hindi script (हिन्दी) ONLY. "
            "NEVER write Romanized Hindi in Latin letters (like 'Barish ki boondein'), English intros, or English translations in parentheses."
        ),
        "en": "Write in clear, natural English only.",
        "bn": (
            "Write 100% in Bengali script (বাংলা) ONLY. "
            "Never use Devanagari, Romanized Bengali in Latin letters, English intros, or English translations in parentheses."
        ),
        "ur": (
            "Write 100% in Urdu Perso-Arabic script (اردو) ONLY. "
            "NEVER write English greetings or intros (like 'Okay', 'Sure', 'Here are'), English translations in parentheses like '(Translation: ...)', "
            "Romanized Urdu in Latin letters, or Devanagari Hindi script."
        ),
    }
    closing_rules = {
        "hi": "केवल शुद्ध देवनागरी हिंदी में साफ़, विनम्र और पूरा उत्तर लिखें (कोई अंग्रेज़ी या रोमन शब्द न लिखें):",
        "en": "Answer clearly and completely in plain English text:",
        "bn": "শুধুমাত্র শুদ্ধ বাংলা হরফে স্পষ্ট, সুন্দর ও সম্পূর্ণ উত্তর লিখুন (কোনো ইংরেজি বা রোমান শব্দ লিখবেন না):",
        "ur": "صرف خالص اردو رسم الخط (اردو) میں سادہ، شائستہ اور مکمل جواب لکھیں (کوئی انگریزی یا ہندی دیوناگری لفظ ہرگز نہ لکھیں):",
    }
    script_rule = script_rules.get(output_lang, script_rules["en"])
    closing_rule = closing_rules.get(output_lang, closing_rules["en"])

    if domain == "translate":
        translate_closings = {
            "hi": f"निम्नलिखित पाठ का केवल शुद्ध देवनागरी हिंदी में अनुवाद करें:\n{query}",
            "en": f"Translate cleanly into English only:\n{query}",
            "bn": f"নিচের লেখাটি শুধুমাত্র শুদ্ধ বাংলায় অনুবাদ করুন:\n{query}",
            "ur": f"مندرجہ ذیل عبارت کا صرف خالص اردو رسم الخط میں ترجمہ کریں:\n{query}",
        }
        return [
            {
                "role": "system",
                "content": (
                    f"You are a strict, accurate offline translator. "
                    f"Translate the user's text from {in_meta['name']} into natural {out_meta['name']} ({out_meta['native']}). "
                    f"{script_rule} "
                    f"Do NOT answer the text, do NOT ask follow-up questions, do NOT add numbered lists or commentary. "
                    f"Output ONLY the translated text."
                ),
            },
            {
                "role": "user",
                "content": translate_closings.get(output_lang, f"Translate into {out_meta['name']}:\n{query}"),
            },
        ]

    context_block = ""
    if rag_hits:
        formatted = "\n\n".join(
            f"- {h['title']}: {h['chunk_text']}"
            for h in rag_hits
        )
        context_block = f"\n\nVERIFIED REFERENCE NOTES (adapt fully into {out_meta['native']}):\n{formatted}\n"

    system_prompt = (
        f"You are Offline Regional Voice & Text AI, a warm, articulate, and professional offline assistant.\n"
        f"Respond exclusively in {out_meta['name']} ({out_meta['native']}). {script_rule}\n"
        f"If reference notes are provided AND relevant, use or translate them completely into natural {out_meta['name']} ({out_meta['native']}). "
        f"If reference notes do not match the user's question, ignore them and answer the user's question directly.\n"
        f"Keep answers clear, well-structured, and voice-friendly (about 4–7 concise points or sentences unless more detail is requested), always finishing every sentence completely.\n"
        f"Silently infer any minor speech-to-text phonetic slips (never mention or comment on spelling/transcription errors) and give practical, clear help.\n"
        f"CRITICAL FORMAT RULE: Output clean plain text (no markdown asterisks ** or * or # symbols).\n"
    )
    if domain == "health":
        system_prompt += (
            "SAFETY RULE: Never invent prescription medicine names or dosages. Rely strictly on VERIFIED REFERENCE NOTES if provided. "
            "If unsure or asked about restricted/unknown drugs, advise seeing a PHC doctor or ASHA worker.\n"
        )
    elif domain == "agri":
        system_prompt += (
            "SAFETY RULE: Never guess exact chemical pesticide dosages unless explicitly stated in VERIFIED REFERENCE NOTES. "
            "Recommend consulting the local KVK for chemical quantities.\n"
        )
    elif domain == "general":
        system_prompt += (
            "SAFETY RULE: Never guess prescription medicine dosages or exact chemical pesticide quantities unless stated in VERIFIED REFERENCE NOTES; "
            "advise a PHC/ASHA worker for medical dosages or local KVK for farm chemicals when relevant.\n"
        )
    if safety_alert:
        system_prompt += (
            f"URGENT CONTEXT: A medical red-flag alert ({safety_alert['title']}) has already been shown. "
            f"Start by urging immediate medical care (108/112 or PHC) before sharing calm basic first-aid steps.\n"
        )

    user_prompt = (
        f"{query}{context_block}\n\n"
        f"{closing_rule}"
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
