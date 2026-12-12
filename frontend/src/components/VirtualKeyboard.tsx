import { Delete, RotateCcw, X } from "lucide-react";
import { useState } from "react";
import type { LanguageCode } from "../api/client";

interface VirtualKeyboardProps {
  lang: LanguageCode;
  onChangeLang: (lang: LanguageCode) => void;
  onInsert: (char: string) => void;
  onBackspace: () => void;
  onClear: () => void;
  onClose: () => void;
}

const KEYBOARD_TABS: { code: LanguageCode; label: string }[] = [
  { code: "hi", label: "हिन्दी" },
  { code: "bn", label: "বাংলা" },
  { code: "ur", label: "اردو" },
  { code: "en", label: "English" },
];

const LAYOUTS: Record<LanguageCode, { primary: string[][]; extra: string[][] }> = {
  hi: {
    primary: [
      ["अ", "आ", "इ", "ई", "उ", "ऊ", "ए", "ऐ", "ओ", "औ", "अं", "अः"],
      ["ा", "ि", "ी", "ु", "ू", "ृ", "े", "ै", "ो", "ौ", "्", "ं", "ँ"],
      ["क", "ख", "ग", "घ", "च", "छ", "ज", "झ", "ट", "ठ", "ड", "ढ", "ण"],
      ["त", "थ", "द", "ध", "न", "प", "फ", "ब", "भ", "म", "य", "र", "ल", "व"],
      ["श", "ष", "स", "ह", "क्ष", "त्र", "ज्ञ", "ड़", "ढ़", "।", ",", "?"],
    ],
    extra: [
      ["०", "१", "२", "३", "४", "५", "६", "७", "८", "९", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
      ["ॉ", "ॅ", "़", "ङ", "ञ", "ऋ", "ऑ", "!", ":", "-", "/", "(", ")"],
    ],
  },
  bn: {
    primary: [
      ["অ", "আ", "ই", "ঈ", "উ", "ঊ", "ঋ", "এ", "ঐ", "ও", "ঔ"],
      ["া", "ি", "ী", "ু", "ূ", "ৃ", "ে", "ৈ", "ো", "ৌ", "্", "ং", "ঃ", "ঁ"],
      ["ক", "খ", "গ", "ঘ", "ঙ", "চ", "ছ", "জ", "ঝ", "ঞ", "ট", "ঠ", "ড", "ঢ", "ণ"],
      ["ত", "থ", "দ", "ধ", "ন", "প", "ফ", "ব", "ভ", "ম", "য", "র", "ল"],
      ["শ", "ষ", "স", "হ", "ড়", "ঢ়", "য়", "ৎ", "।", ",", "?"],
    ],
    extra: [
      ["০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
      ["!", ":", "-", "/", "(", ")", "'", "\""],
    ],
  },
  ur: {
    primary: [
      ["ا", "آ", "ب", "پ", "ت", "ٹ", "ث", "ج", "چ", "ح", "خ", "د", "ڈ", "ذ"],
      ["ر", "ڑ", "ز", "ژ", "س", "ش", "ص", "ض", "ط", "ظ", "ع", "غ", "ف", "ق"],
      ["ک", "گ", "ل", "م", "ن", "ں", "و", "ہ", "ھ", "ء", "ی", "ے", "ئ", "ؤ"],
      ["َ", "ِ", "ُ", "ّ", "ْ", "ً", "۔", "،", "؟", "!", ":", "-"],
    ],
    extra: [
      ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
      ["/", "(", ")", "'", "\""],
    ],
  },
  en: {
    primary: [
      ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p"],
      ["a", "s", "d", "f", "g", "h", "j", "k", "l"],
      ["z", "x", "c", "v", "b", "n", "m", ",", ".", "?"],
    ],
    extra: [
      ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
      ["A", "S", "D", "F", "G", "H", "J", "K", "L"],
      ["Z", "X", "C", "V", "B", "N", "M", "!", "'", "-"],
      ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "/", ":"],
    ],
  },
};

export function VirtualKeyboard({
  lang,
  onChangeLang,
  onInsert,
  onBackspace,
  onClear,
  onClose,
}: VirtualKeyboardProps) {
  const [showExtra, setShowExtra] = useState(false);
  const layout = LAYOUTS[lang] ?? LAYOUTS.hi;
  const rows = showExtra ? layout.extra : layout.primary;

  return (
    <section className="vkbd-panel" aria-label="On-screen regional language keyboard">
      <div className="vkbd-header">
        <div className="vkbd-tabs" role="tablist" aria-label="Keyboard language">
          {KEYBOARD_TABS.map((tab) => (
            <button
              key={tab.code}
              type="button"
              role="tab"
              aria-selected={lang === tab.code}
              className={`vkbd-tab ${lang === tab.code ? "vkbd-tab-active" : ""}`}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => onChangeLang(tab.code)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="vkbd-tools">
          <button
            type="button"
            className={`vkbd-tool-btn ${showExtra ? "vkbd-tool-active" : ""}`}
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => setShowExtra((v) => !v)}
          >
            {lang === "en" ? (showExtra ? "abc" : "ABC / 123") : showExtra ? "Letters" : "123 / More"}
          </button>
          <button
            type="button"
            className="vkbd-tool-btn"
            aria-label="Clear input"
            title="Clear"
            onMouseDown={(e) => e.preventDefault()}
            onClick={onClear}
          >
            <RotateCcw size={14} aria-hidden="true" />
          </button>
          <button
            type="button"
            className="vkbd-tool-btn"
            aria-label="Close keyboard"
            title="Close"
            onMouseDown={(e) => e.preventDefault()}
            onClick={onClose}
          >
            <X size={15} aria-hidden="true" />
          </button>
        </div>
      </div>

      <div className="vkbd-rows" dir={lang === "ur" ? "rtl" : "ltr"}>
        {rows.map((row, rIdx) => (
          <div key={rIdx} className="vkbd-row">
            {row.map((ch) => (
              <button
                key={`${rIdx}-${ch}`}
                type="button"
                className="vkbd-key"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => onInsert(ch)}
              >
                {ch}
              </button>
            ))}
          </div>
        ))}
      </div>

      <div className="vkbd-bottom-row">
        <button
          type="button"
          className="vkbd-key vkbd-space-key"
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => onInsert(" ")}
        >
          Space
        </button>
        <button
          type="button"
          className="vkbd-key vkbd-back-key"
          aria-label="Backspace"
          onMouseDown={(e) => e.preventDefault()}
          onClick={onBackspace}
        >
          <Delete size={16} aria-hidden="true" />
          <span>Backspace</span>
        </button>
      </div>
    </section>
  );
}
