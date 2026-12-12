export type LanguageCode = "hi" | "en" | "bn" | "ur";
export type DomainCode = "agri" | "health" | "edu" | "translate" | "general";
export type StorageProfile = "light" | "micro" | "full";

export interface Citation {
  title: string;
  source_name: string;
  language: string;
  domain: string;
  score: number;
}

export interface SafetyAlert {
  severity: string;
  title: string;
  message: string;
  helplines: string[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  input_mode: "text" | "voice";
  input_lang: LanguageCode;
  output_lang: LanguageCode;
  content: string;
  transcript_confidence?: number | null;
  citations: Citation[];
  safety_alert?: SafetyAlert | null;
  audio_url?: string | null;
  clean_text_for_tts?: string;
  browser_tts_fallback?: boolean;
  engine_mode?: string;
}

export interface StreamHandlers {
  onMeta?: (meta: {
    conversation_id: string;
    transcript?: string | null;
    transcript_confidence?: number | null;
    rag_grounded: boolean;
    citations: Citation[];
    safety_alert?: SafetyAlert | null;
    kb_gap_logged: boolean;
  }) => void;
  onToken?: (delta: string, engineMode: string) => void;
  onAudio?: (audio: {
    audio_url: string | null;
    engine: string;
    clean_text: string;
    browser_tts_fallback: boolean;
  }) => void;
  onDone?: (done: {
    conversation_id: string;
    full_text: string;
    engine_mode: string;
    tts?: {
      audio_url: string | null;
      engine: string;
      clean_text: string;
      browser_tts_fallback: boolean;
    };
  }) => void;
}

async function consumeSseStream(response: Response, handlers: StreamHandlers): Promise<void> {
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errJson = await response.json();
      if (errJson?.detail) detail = errJson.detail;
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  if (!response.body) {
    throw new Error("Streaming response body missing.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      let eventName = "message";
      const dataLines: string[] = [];
      for (const line of frame.split("\n")) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }
      if (!dataLines.length) continue;
      const payload = JSON.parse(dataLines.join("\n"));
      if (eventName === "meta") handlers.onMeta?.(payload);
      else if (eventName === "token") handlers.onToken?.(payload.delta, payload.engine_mode);
      else if (eventName === "audio") handlers.onAudio?.(payload);
      else if (eventName === "done") handlers.onDone?.(payload);
    }
  }
}

export async function streamTextQuery(
  params: {
    text: string;
    conversation_id?: string | null;
    input_lang: LanguageCode;
    output_lang: LanguageCode;
    domain: DomainCode;
    tts_enabled: boolean;
    signal?: AbortSignal;
  },
  handlers: StreamHandlers
): Promise<void> {
  const { signal, ...body } = params;
  const resp = await fetch("/api/query/text", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  await consumeSseStream(resp, handlers);
}

export async function streamVoiceQuery(
  params: {
    audioBlob: Blob;
    conversation_id?: string | null;
    input_lang: LanguageCode;
    output_lang: LanguageCode;
    domain: DomainCode;
    tts_enabled: boolean;
    signal?: AbortSignal;
  },
  handlers: StreamHandlers
): Promise<void> {
  const form = new FormData();
  form.append("audio", params.audioBlob, "recording.wav");
  if (params.conversation_id) form.append("conversation_id", params.conversation_id);
  form.append("input_lang", params.input_lang);
  form.append("output_lang", params.output_lang);
  form.append("domain", params.domain);
  form.append("tts_enabled", String(params.tts_enabled));

  const resp = await fetch("/api/query/voice", {
    method: "POST",
    body: form,
    signal: params.signal,
  });
  await consumeSseStream(resp, handlers);
}

export async function fetchDiagnostics(): Promise<any> {
  const resp = await fetch("/api/diagnostics");
  if (!resp.ok) throw new Error("Could not load diagnostics");
  return resp.json();
}

export async function fetchConversations(): Promise<any[]> {
  const resp = await fetch("/api/conversations");
  if (!resp.ok) return [];
  const data = await resp.json();
  return data.conversations ?? [];
}

export async function fetchConversationMessages(conversationId: string): Promise<ChatMessage[]> {
  const resp = await fetch(`/api/conversations/${encodeURIComponent(conversationId)}/messages`);
  if (!resp.ok) return [];
  const data = await resp.json();
  return data.messages ?? [];
}

export async function fetchSyncStatus(): Promise<any> {
  const resp = await fetch("/api/sync/status");
  if (!resp.ok) throw new Error("Could not load sync status");
  return resp.json();
}

export async function triggerSyncNow(): Promise<any> {
  const resp = await fetch("/api/sync/now", { method: "POST" });
  if (!resp.ok) throw new Error("Sync failed");
  return resp.json();
}

export async function switchProfile(profile: StorageProfile): Promise<any> {
  const resp = await fetch("/api/settings/profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile }),
  });
  if (!resp.ok) throw new Error("Profile switch failed");
  return resp.json();
}

export async function importKbPack(file: File): Promise<any> {
  const form = new FormData();
  form.append("pack_file", file);
  const resp = await fetch("/api/kb/import", { method: "POST", body: form });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}));
    throw new Error(err?.detail || "Import failed");
  }
  return resp.json();
}

export async function sendFeedback(
  messageId: string,
  rating: "up" | "down",
  domain: DomainCode,
  language: LanguageCode
): Promise<void> {
  await fetch("/api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message_id: messageId, rating, domain, language }),
  });
}
