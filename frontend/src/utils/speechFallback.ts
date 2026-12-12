import type { LanguageCode } from "../api/client";

const BCP47_MAP: Record<LanguageCode, string> = {
  hi: "hi-IN",
  en: "en-IN",
  bn: "bn-IN",
  ur: "ur-PK",
};

const SILENT_WAV_DATA_URI =
  "data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA";

let sharedAudio: HTMLAudioElement | null = null;
let audioUnlocked = false;
let playbackToken = 0;

function getSharedAudio(): HTMLAudioElement {
  if (!sharedAudio) {
    sharedAudio = new Audio();
  }
  return sharedAudio;
}

/**
 * Unlock a single reusable HTMLAudioElement synchronously inside a user gesture
 * so Chrome/Edge allow playback even after long (10-40s) offline TTS synthesis.
 */
export function unlockAudioPlayback(): void {
  if (audioUnlocked) return;
  try {
    const audio = getSharedAudio();
    audio.muted = true;
    audio.src = SILENT_WAV_DATA_URI;
    const playPromise = audio.play();
    if (playPromise) {
      void playPromise
        .then(() => {
          audio.pause();
          audio.currentTime = 0;
          audio.muted = false;
          audioUnlocked = true;
        })
        .catch(() => {
          audio.muted = false;
        });
    }
  } catch {
    // Ignore autoplay unlock errors
  }
}

export function stopAllPlayback(): void {
  playbackToken += 1;
  if (sharedAudio) {
    sharedAudio.onended = null;
    sharedAudio.onerror = null;
    sharedAudio.pause();
    try {
      sharedAudio.currentTime = 0;
    } catch {
      // ignore reset errors before metadata load
    }
  }
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}

export function playAssistantAudio(
  opts: {
    audioUrl?: string | null;
    text: string;
    lang: LanguageCode;
    rate: number;
  },
  onEnd?: () => void
): void {
  stopAllPlayback();
  const myToken = playbackToken;

  if (opts.audioUrl) {
    const audio = getSharedAudio();
    audio.muted = false;
    audio.src = opts.audioUrl;
    audio.playbackRate = opts.rate;
    audio.onended = () => {
      if (myToken !== playbackToken) return;
      onEnd?.();
    };
    audio.onerror = () => {
      if (myToken !== playbackToken) return;
      speakViaBrowser(opts.text, opts.lang, opts.rate, myToken, onEnd);
    };
    void audio.play().catch((err) => {
      if (myToken !== playbackToken) return;
      // Ignore AbortError when interrupted by a newer click
      if (err instanceof DOMException && err.name === "AbortError") return;
      // If autoplay was somehow blocked, leave the Listen button ready rather than failing silently on Web Speech.
      if (err instanceof DOMException && err.name === "NotAllowedError") {
        onEnd?.();
        return;
      }
      speakViaBrowser(opts.text, opts.lang, opts.rate, myToken, onEnd);
    });
    return;
  }

  speakViaBrowser(opts.text, opts.lang, opts.rate, myToken, onEnd);
}

function speakViaBrowser(
  text: string,
  lang: LanguageCode,
  rate: number,
  token: number,
  onEnd?: () => void
): void {
  if (token !== playbackToken || !("speechSynthesis" in window) || !text.trim()) {
    onEnd?.();
    return;
  }
  const clean = text.replace(/[*_`#>]+/g, "").trim();
  window.setTimeout(() => {
    if (token !== playbackToken) return;
    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.lang = BCP47_MAP[lang] ?? "en-IN";
    utterance.rate = rate;
    utterance.onend = () => {
      if (token === playbackToken) onEnd?.();
    };
    utterance.onerror = () => {
      if (token === playbackToken) onEnd?.();
    };
    window.speechSynthesis.speak(utterance);
  }, 40);
}
