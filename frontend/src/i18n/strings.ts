import type { DomainCode, LanguageCode } from "../api/client";

export const LANGUAGE_OPTIONS: { code: LanguageCode; label: string; native: string; dir: "ltr" | "rtl" }[] = [
  { code: "hi", label: "Hindi", native: "हिन्दी", dir: "ltr" },
  { code: "en", label: "English", native: "English", dir: "ltr" },
  { code: "bn", label: "Bengali", native: "বাংলা", dir: "ltr" },
  { code: "ur", label: "Urdu", native: "اردو", dir: "rtl" },
];

export const UI_TEXT: Record<
  LanguageCode,
  {
    offline: string;
    online: string;
    newChat: string;
    settings: string;
    menu: string;
    askMode: string;
    translateMode: string;
    yourLang: string;
    replyLang: string;
    voiceOn: string;
    voiceOff: string;
    topicsHeading: string;
    recentHeading: string;
    noRecent: string;
    offlineBadgeTitle: string;
    offlineBadgeDesc: string;
    savedGuidesLabel: string;
    welcomeTitle: string;
    welcomeHint: string;
    translateTitle: string;
    translateHint: string;
    speak: string;
    stopSend: string;
    cancel: string;
    send: string;
    stop: string;
    listen: string;
    fixWords: string;
    thanks: string;
    placeholderAsk: string;
    placeholderTranslate: string;
    listeningNote: string;
    thinkingNote: string;
    fromGuide: string;
  }
> = {
  hi: {
    offline: "बिना इंटरनेट चल रहा है",
    online: "इंटरनेट जुड़ा है",
    newChat: "नई बातचीत",
    settings: "सेटिंग्स",
    menu: "विषय और इतिहास",
    askMode: "कुछ भी पूछें",
    translateMode: "अनुवाद करें",
    yourLang: "आपकी भाषा",
    replyLang: "जवाब की भाषा",
    voiceOn: "आवाज़ चालू",
    voiceOff: "आवाज़ बंद",
    topicsHeading: "विषय चुनें",
    recentHeading: "पुरानी बातचीत",
    noRecent: "अभी कोई पुरानी बातचीत नहीं है।",
    offlineBadgeTitle: "100% ऑफ़लाइन तैयार",
    offlineBadgeDesc: "बिना मोबाइल डेटा और बिना Wi-Fi के आवाज़ व टेक्स्ट सहायता।",
    savedGuidesLabel: "स्थानीय गाइड",
    welcomeTitle: "बोलकर या लिखकर कुछ भी पूछें",
    welcomeHint: "नीचे किसी भी सुझाव पर टैप करें या माइक दबाकर बात करें।",
    translateTitle: "किसी भी भाषा में तुरंत अनुवाद",
    translateHint: "ऊपर भाषा चुनें, फिर बोलकर या लिखकर तुरंत अनुवाद पाएं।",
    speak: "बोलें",
    stopSend: "भेजें",
    cancel: "रद्द करें",
    send: "भेजें",
    stop: "रोकें",
    listen: "सुनें",
    fixWords: "शब्द सुधारें",
    thanks: "धन्यवाद!",
    placeholderAsk: "यहाँ लिखें या 'बोलें' दबाएं...",
    placeholderTranslate: "अनुवाद के लिए यहाँ लिखें या बोलें...",
    listeningNote: "सुन रहा हूँ... बात पूरी होने पर 'भेजें' दबाएं",
    thinkingNote: "जवाब तैयार हो रहा है...",
    fromGuide: "स्रोत:",
  },
  en: {
    offline: "Working Offline",
    online: "Connected",
    newChat: "New Chat",
    settings: "Settings",
    menu: "Topics & History",
    askMode: "Ask Anything",
    translateMode: "Translate",
    yourLang: "Your Language",
    replyLang: "Reply Language",
    voiceOn: "Voice On",
    voiceOff: "Voice Off",
    topicsHeading: "Topics",
    recentHeading: "Recent Chats",
    noRecent: "No saved chats yet.",
    offlineBadgeTitle: "100% Offline Ready",
    offlineBadgeDesc: "Runs on-device with zero mobile data and zero Wi-Fi.",
    savedGuidesLabel: "Saved Guides",
    welcomeTitle: "Ask anything by voice or text",
    welcomeHint: "Click any suggestion below to start, or press Speak to talk.",
    translateTitle: "Instant offline translation",
    translateHint: "Choose your languages above, then speak or type to translate.",
    speak: "Speak",
    stopSend: "Send Voice",
    cancel: "Cancel",
    send: "Send",
    stop: "Stop",
    listen: "Listen",
    fixWords: "Fix words",
    thanks: "Thanks!",
    placeholderAsk: "Type a question or press Speak...",
    placeholderTranslate: "Type or speak what you want to translate...",
    listeningNote: "Listening... tap Send Voice when you finish speaking",
    thinkingNote: "Preparing your answer...",
    fromGuide: "Guide:",
  },
  bn: {
    offline: "ইন্টারনেট ছাড়াই চলছে",
    online: "ইন্টারনেট যুক্ত",
    newChat: "নতুন কথা",
    settings: "সেটিংস",
    menu: "বিষয় ও ইতিহাস",
    askMode: "যেকোনো প্রশ্ন করুন",
    translateMode: "অনুবাদ করুন",
    yourLang: "আপনার ভাষা",
    replyLang: "উত্তরের ভাষা",
    voiceOn: "ভয়েস চালু",
    voiceOff: "ভয়েস বন্ধ",
    topicsHeading: "বিষয়সমূহ",
    recentHeading: "আগের কথোপকথন",
    noRecent: "এখনও কোনো পুরনো কথা নেই।",
    offlineBadgeTitle: "১০০% অফলাইন প্রস্তুত",
    offlineBadgeDesc: "মোবাইল ডেটা বা ওয়াই-ফাই ছাড়াই ডিভাইসে চলে।",
    savedGuidesLabel: "সংরক্ষিত গাইড",
    welcomeTitle: "বলে বা লিখে যেকোনো কিছু জিজ্ঞাসা করুন",
    welcomeHint: "শুরু করতে নিচের যেকোনো কার্ডে ট্যাপ করুন বা 'বলুন' চাপুন।",
    translateTitle: "তাৎক্ষণিক অফলাইন অনুবাদ",
    translateHint: "উপরে ভাষা বেছে নিয়ে বলুন বা লিখুন — সাথে সাথে অনুবাদ পাবেন।",
    speak: "বলুন",
    stopSend: "পাঠান",
    cancel: "বাতিল",
    send: "পাঠান",
    stop: "থামান",
    listen: "শুনুন",
    fixWords: "শব্দ ঠিক করুন",
    thanks: "ধন্যবাদ!",
    placeholderAsk: "এখানে লিখুন বা 'বলুন' চাপুন...",
    placeholderTranslate: "অনুবাদের জন্য লিখুন বা বলুন...",
    listeningNote: "শুনছি... কথা শেষ হলে 'পাঠান' চাপুন",
    thinkingNote: "উত্তর তৈরি হচ্ছে...",
    fromGuide: "গাইড:",
  },
  ur: {
    offline: "انٹرنیٹ کے بغیر کام کر رہا ہے",
    online: "انٹرنیٹ منسلک ہے",
    newChat: "نئی گفتگو",
    settings: "سیٹنگز",
    menu: "موضوعات اور تاریخ",
    askMode: "کچھ بھی پوچھیں",
    translateMode: "ترجمہ کریں",
    yourLang: "آپ کی زبان",
    replyLang: "جواب کی زبان",
    voiceOn: "آواز آن",
    voiceOff: "آواز آف",
    topicsHeading: "موضوعات",
    recentHeading: "پچھلی گفتگو",
    noRecent: "ابھی کوئی پرانی گفتگو نہیں ہے۔",
    offlineBadgeTitle: "100% آف لائن تیار",
    offlineBadgeDesc: "موبائل ڈیٹا اور وائی فائی کے بغیر براہِ راست ڈیوائس پر۔",
    savedGuidesLabel: "محفوظ گائیڈز",
    welcomeTitle: "بول کر یا لکھ کر کچھ بھی پوچھیں",
    welcomeHint: "شروع کرنے کے لیے نیچے دی گئی کسی مثال پر ٹیپ کریں یا بولیں۔",
    translateTitle: "فوری آف لائن ترجمہ",
    translateHint: "اوپر زبانیں منتخب کریں اور ترجمے کے لیے بولیں یا لکھیں۔",
    speak: "بولیں",
    stopSend: "بھیجیں",
    cancel: "منسوخ",
    send: "بھیجیں",
    stop: "روکیں",
    listen: "سنیں",
    fixWords: "الفاظ درست کریں",
    thanks: "شکریہ!",
    placeholderAsk: "یہاں لکھیں یا 'بولیں' دبائیں...",
    placeholderTranslate: "ترجمے کے لیے لکھیں یا بولیں...",
    listeningNote: "سن رہا ہوں... بات مکمل ہونے پر 'بھیجیں' دبائیں",
    thinkingNote: "جواب تیار ہو رہا ہے...",
    fromGuide: "گائیڈ:",
  },
};

export const TOPIC_CARDS: {
  id: DomainCode;
  labels: Record<LanguageCode, string>;
  descs: Record<LanguageCode, string>;
}[] = [
  {
    id: "general",
    labels: { hi: "सभी विषय", en: "All Topics", bn: "সব বিষয়", ur: "تمام موضوعات" },
    descs: {
      hi: "सवाल अपने आप सही विषय से जुड़ता है",
      en: "Automatically finds the right guide",
      bn: "নিজে থেকেই সঠিক গাইড খুঁজে দেয়",
      ur: "خودکار طور پر درست رہنمائی تلاش کرے",
    },
  },
  {
    id: "agri",
    labels: { hi: "खेती और फसल", en: "Farming & Crops", bn: "কৃষি ও ফসল", ur: "زراعت اور فصلیں" },
    descs: {
      hi: "फसल रोग, मिट्टी, सिंचाई व योजनाएं",
      en: "Crop care, soil health & farmer schemes",
      bn: "ফসলের রোগ, মাটি ও কৃষি প্রকল্প",
      ur: "فصلوں کی دیکھ بھال، مٹی اور اسکیمیں",
    },
  },
  {
    id: "health",
    labels: { hi: "स्वास्थ्य और मदद", en: "Health & First-Aid", bn: "স্বাস্থ্য ও প্রাথমিক চিকিৎসা", ur: "صحت اور ابتدائی امداد" },
    descs: {
      hi: "ORS, बुखार देखभाल व आपातकालीन सलाह",
      en: "ORS, fever care & emergency guidance",
      bn: "ORS, জ্বর ও জরুরি প্রাথমিক চিকিৎসা",
      ur: "او آر ایس، بخار اور ہنگامی مشورہ",
    },
  },
  {
    id: "edu",
    labels: { hi: "पढ़ाई और सीख", en: "Learning & Daily Skills", bn: "পড়াশোনা ও শিক্ষা", ur: "تعلیم اور روزمرہ ہنر" },
    descs: {
      hi: "गणित, विज्ञान, डिजिटल सुरक्षा",
      en: "Math, science & digital scam safety",
      bn: "গণিত, বিজ্ঞান ও ডিজিটাল নিরাপত্তা",
      ur: "ریاضی، سائنس اور ڈیجیٹل حفاظت",
    },
  },
];

// Prompts strictly matched to the user's selected `Your Language`!
export const PROMPTS_BY_LANG: Record<
  LanguageCode,
  Record<Exclude<DomainCode, "translate">, { tag: string; text: string }[]>
> = {
  hi: {
    general: [
      { tag: "खेती", text: "मेरे धान के पत्ते पीले और भूरे पड़ रहे हैं, क्या करूँ?" },
      { tag: "सेहत", text: "बच्चे को सुबह से दस्त हो रहे हैं, घर पर ORS कैसे बनाएं?" },
      { tag: "पढ़ाई", text: "पढ़ने बैठता हूँ तो ध्यान भटक जाता है, कोई आसान तरीका बताओ।" },
      { tag: "सुरक्षा", text: "अनजान नंबर से फोन आया है और बैंक का OTP मांग रहा है, क्या करूँ?" },
    ],
    agri: [
      { tag: "धान रोग", text: "धान की पत्तियों पर भूरे धब्बे आ रहे हैं, क्या करूँ?" },
      { tag: "योजना", text: "मेरा पीएम किसान का पैसा नहीं आया है, कहाँ चेक करूँ?" },
      { tag: "सिंचाई", text: "कम पानी में खेत की नमी कैसे बचाएं?" },
      { tag: "रबी फसल", text: "गेहूँ में पीला रतुआ दिखने पर क्या करना चाहिए?" },
    ],
    health: [
      { tag: "ORS", text: "दस्त और पानी की कमी में ORS घोल कैसे बनाएं?" },
      { tag: "आपातकाल", text: "खेत में सांप ने काट लिया है, तुरंत क्या करें?" },
      { tag: "चोट / जलन", text: "हाथ थोड़ा जल जाए या कट जाए तो प्राथमिक उपचार क्या है?" },
      { tag: "बच्चे", text: "बच्चे को तेज बुखार और उल्टी हो रही है, क्या करना चाहिए?" },
    ],
    edu: [
      { tag: "ध्यान", text: "पढ़ने बैठता हूँ तो ध्यान भटक जाता है, कोई आसान तरीका बताओ।" },
      { tag: "गणित", text: "500 का 10 प्रतिशत और साधारण ब्याज कैसे निकालते हैं?" },
      { tag: "विज्ञान", text: "पौधे अपना भोजन कैसे बनाते हैं, आसान शब्दों में समझाओ।" },
      { tag: "डिजिटल सुरक्षा", text: "UPI से पैसे लेने के लिए क्या PIN डालना जरूरी होता है?" },
    ],
  },
  en: {
    general: [
      { tag: "Farming", text: "My rice leaves are getting brown spots, what should I do?" },
      { tag: "Health", text: "My child has diarrhea, how do I mix ORS safely at home?" },
      { tag: "Learning", text: "How can I stay focused while studying?" },
      { tag: "Safety", text: "Someone asked me to scan a QR code to receive money, is that safe?" },
    ],
    agri: [
      { tag: "Rice Care", text: "Brown spots are appearing on paddy leaves, what should I do?" },
      { tag: "Soil", text: "How can I conserve soil moisture on a small farm?" },
      { tag: "Watering", text: "What is the best time of day to irrigate crops to save water?" },
      { tag: "Seeds", text: "Why is seed treatment important before sowing paddy?" },
    ],
    health: [
      { tag: "Hydration", text: "How do I prepare ORS at home and when should I visit a clinic?" },
      { tag: "Emergency", text: "What are the immediate first-aid do's and don'ts for a snakebite?" },
      { tag: "Burns", text: "What is safe first-aid for a minor kitchen burn?" },
      { tag: "Danger Signs", text: "What warning signs in a sick child require going to a PHC right away?" },
    ],
    edu: [
      { tag: "UPI Safety", text: "How do I protect myself from OTP and QR code bank scams?" },
      { tag: "Math", text: "How do I calculate 10% of 500 and simple interest easily?" },
      { tag: "Science", text: "Explain photosynthesis in simple everyday words." },
      { tag: "Focus", text: "Share 3 simple habits to study better without distractions." },
    ],
  },
  bn: {
    general: [
      { tag: "কৃষি", text: "ধানের পাতায় বাদামী দাগ পড়ে যাচ্ছে, কী করব?" },
      { tag: "স্বাস্থ্য", text: "বাচ্চার ডায়রিয়া হয়েছে, ঘরে কীভাবে ORS বানাব?" },
      { tag: "পড়াশোনা", text: "সালোকসংশ্লেষ কী? সহজ ভাষায় বোঝাও।" },
      { tag: "নিরাপত্তা", text: "কেউ ফোনে ব্যাংকের OTP বা UPI পিন চাইলে কী করব?" },
    ],
    agri: [
      { tag: "ধান রোগ", text: "ধানের পাতায় বাদামী দাগ হলে প্রতিকার কী?" },
      { tag: "মাটি", text: "ছোট জমিতে মাটির আর্দ্রতা ধরে রাখার সহজ উপায় কী?" },
      { tag: "সার", text: "ধান চাষে পটাশ ও জিংকের অভাব হলে কী লক্ষণ দেখা যায়?" },
      { tag: "জলসেচ", text: "জল বাঁচাতে দিনের কোন সময়ে সেচ দেওয়া ভালো?" },
    ],
    health: [
      { tag: "ORS", text: "১ লিটার জলে সঠিকভাবে ORS তৈরির নিয়ম বলো।" },
      { tag: "জরুরি", text: "সাপে কামড়েছে, এখনই কী করা উচিত আর কী করা যাবে না?" },
      { tag: "সতর্কতা", text: "শিশুর খুব জ্বর আর বারবার বমি হলে কী করব?" },
      { tag: "পরিচ্ছন্নতা", text: "পানীয় জল জীবাণুমুক্ত রাখার সবচেয়ে সহজ উপায় কী?" },
    ],
    edu: [
      { tag: "বিজ্ঞান", text: "সালোকসংশ্লেষ কীভাবে হয়, সহজ করে বলো।" },
      { tag: "গণিত", text: "৫০০ টাকার ১০ শতাংশ এবং সরল সুদ কীভাবে বের করব?" },
      { tag: "মনোযোগ", text: "পড়াশোনায় মন বসানোর ৩টি সহজ উপায় বলো।" },
      { tag: "সুরক্ষা", text: "UPI-তে টাকা পেতে গেলে কি পিন দিতে হয়?" },
    ],
  },
  ur: {
    general: [
      { tag: "زراعت", text: "دھان کے پتوں پر بھورے دھبے آ رہے ہیں، کیا کروں؟" },
      { tag: "صحت", text: "اسہال اور پانی کی کمی میں گھر پر او آر ایس کیسے بنائیں؟" },
      { tag: "صفائی", text: "پینے کا پانی صاف اور محفوظ رکھنے کا آسان طریقہ بتائیں۔" },
      { tag: "حفاظت", text: "فون پر کوئی بینک کا OTP یا PIN مانگے تو کیا کریں؟" },
    ],
    agri: [
      { tag: "فصل", text: "دھان کے پتوں پر بھورے دھبے کیوں آتے ہیں اور بچاؤ کیسے کریں؟" },
      { tag: "مٹی", text: "کھیت میں مٹی کی نمی برقرار رکھنے کے آسان طریقے کیا ہیں؟" },
      { tag: "کھاد", text: "فصل کے لیے متوازن پوٹاش اور زنک کیوں ضروری ہے؟" },
      { tag: "آبپاشی", text: "پانی بچانے کے لیے کھیت کو کس وقت پانی دینا بہتر ہے؟" },
    ],
    health: [
      { tag: "او آر ایس", text: "1 لیٹر پانی میں ORS گھول بنانے کا صحیح طریقہ کیا ہے؟" },
      { tag: "ہنگامی", text: "سانپ کے کاٹنے پر فوری طور پر کیا کرنا چاہیے اور کیا نہیں؟" },
      { tag: "بچے", text: "بچے کو تیز بخار اور مسلسل قے ہو تو کون سی علامات خطرناک ہیں؟" },
      { tag: "صفائی", text: "ہاتھ دھونے اور صاف پانی پینے سے کن بیماریوں سے بچا جا سکتا ہے؟" },
    ],
    edu: [
      { tag: "پانی", text: "پینے کے پانی کو جراثیم سے پاک کرنے کا سب سے آسان طریقہ کیا ہے؟" },
      { tag: "ریاضی", text: "500 کا 10 فیصد اور سادہ منافع کیسے نکالتے ہیں؟" },
      { tag: "توجہ", text: "پڑھائی میں توجہ بہتر بنانے کے 3 آسان طریقے بتائیں۔" },
      { tag: "آن لائن تحفظ", text: "UPI سے پیسے وصول کرنے کے لیے کیا PIN ڈالنا ضروری ہوتا ہے؟" },
    ],
  },
};

export const TRANSLATE_PROMPTS_BY_LANG: Record<LanguageCode, { tag: string; text: string }[]> = {
  hi: [
    { tag: "खेती", text: "आज खेत में पानी देने से पहले मिट्टी की नमी जरूर देख लें।" },
    { tag: "सेहत", text: "बच्चे को उबालकर ठंडा किया हुआ पानी और ORS पिलाएं।" },
    { tag: "बाज़ार", text: "मैं इस उत्पाद की कीमत जानना चाहता हूँ।" },
    { tag: "सहायता", text: "कृपया नज़दीकी स्वास्थ्य केंद्र का रास्ता बताइए।" },
  ],
  en: [
    { tag: "Market", text: "I want to know the price of this product." },
    { tag: "Health", text: "Visit your nearest health centre immediately if fever stays high." },
    { tag: "Farming", text: "Check soil moisture before watering the field today." },
    { tag: "Safety", text: "Never share your bank OTP or UPI PIN with anyone." },
  ],
  bn: [
    { tag: "কৃষি", text: "আজ মাঠে জল দেওয়ার আগে মাটির আর্দ্রতা দেখে নিন।" },
    { tag: "স্বাস্থ্য", text: "জ্বর না কমলে দ্রুত নিকটবর্তী স্বাস্থ্য কেন্দ্রে যান।" },
    { tag: "বাজার", text: "আমি এই জিনিসটির দাম জানতে চাই।" },
    { tag: "সতর্কতা", text: "আপনার ব্যাংকের OTP বা পিন কখনোই কাউকে বলবেন না।" },
  ],
  ur: [
    { tag: "زراعت", text: "آج کھیت کو پانی دینے سے پہلے مٹی کی نمی ضرور چیک کریں۔" },
    { tag: "صحت", text: "پینے کا پانی ہمیشہ ڈھانپ کر اور صاف برتن میں رکھیں۔" },
    { tag: "بازار", text: "میں اس چیز کی قیمت معلوم کرنا چاہتا ہوں۔" },
    { tag: "مدد", text: "براہِ کرم قریبی صحت مرکز کا پتہ بتائیں۔" },
  ],
};
