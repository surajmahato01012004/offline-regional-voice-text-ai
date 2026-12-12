import { useEffect, useRef, useState } from "react";
import {
  ArrowLeftRight,
  AlertTriangle,
  BookOpen,
  Check,
  Clock,
  HeartPulse,
  GraduationCap,
  Keyboard,
  Languages,
  Layers,
  Menu,
  MessageCircle,
  Mic,
  MicOff,
  Moon,
  Pencil,
  Plus,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
  Sprout,
  Square,
  Sun,
  ThumbsDown,
  ThumbsUp,
  Volume2,
  VolumeX,
  Wifi,
  WifiOff,
  X,
} from "lucide-react";
import {
  fetchConversationMessages,
  fetchConversations,
  fetchDiagnostics,
  sendFeedback,
  streamTextQuery,
  streamVoiceQuery,
  type ChatMessage,
  type DomainCode,
  type LanguageCode,
} from "./api/client";
import { DiagnosticsDialog } from "./components/DiagnosticsDialog";
import { VirtualKeyboard } from "./components/VirtualKeyboard";
import {
  LANGUAGE_OPTIONS,
  PROMPTS_BY_LANG,
  TOPIC_CARDS,
  TRANSLATE_PROMPTS_BY_LANG,
  UI_TEXT,
} from "./i18n/strings";
import { playAssistantAudio, stopAllPlayback, unlockAudioPlayback } from "./utils/speechFallback";
import { WavMicRecorder } from "./utils/wavRecorder";

function TopicIcon({ id }: { id: DomainCode }) {
  if (id === "agri") return <Sprout size={18} aria-hidden="true" />;
  if (id === "health") return <HeartPulse size={18} aria-hidden="true" />;
  if (id === "edu") return <GraduationCap size={18} aria-hidden="true" />;
  return <Layers size={18} aria-hidden="true" />;
}

export function App() {
  const [inputLang, setInputLang] = useState<LanguageCode>("hi");
  const [outputLang, setOutputLang] = useState<LanguageCode>("hi");
  const [mode, setMode] = useState<"ask" | "translate">("ask");
  const [topicFilter, setTopicFilter] = useState<DomainCode>("general");
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [speechRate, setSpeechRate] = useState<number>(1.0);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversations, setConversations] = useState<any[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [draftText, setDraftText] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [playingMessageId, setPlayingMessageId] = useState<string | null>(null);
  const [feedbackMap, setFeedbackMap] = useState<Record<string, "up" | "down">>({});
  const [errorBanner, setErrorBanner] = useState<string>("");
  const [pendingSync, setPendingSync] = useState(0);
  const [savedGuidesCount, setSavedGuidesCount] = useState(0);
  const [browserOnline, setBrowserOnline] = useState(navigator.onLine);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [keyboardOpen, setKeyboardOpen] = useState(false);
  const [keyboardLang, setKeyboardLang] = useState<LanguageCode>("hi");
  const [theme, setTheme] = useState<"light" | "dark">("light");

  const recorderRef = useRef<WavMicRecorder | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  const t = UI_TEXT[inputLang];
  const effectiveDomain: DomainCode = mode === "translate" ? "translate" : topicFilter;

  const refreshStatus = async () => {
    try {
      const [diag, convs] = await Promise.all([fetchDiagnostics(), fetchConversations()]);
      setPendingSync(diag.pending_sync ?? 0);
      setSavedGuidesCount(diag.kb?.total_chunks ?? 0);
      setConversations(convs.slice(0, 6));
    } catch {
      // Backend might still be booting
    }
  };

  useEffect(() => {
    setKeyboardLang(inputLang);
  }, [inputLang]);

  useEffect(() => {
    void refreshStatus();
    const onOnline = () => setBrowserOnline(true);
    const onOffline = () => setBrowserOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isRecording]);

  const swapLanguages = () => {
    setInputLang(outputLang);
    setOutputLang(inputLang);
  };

  const cycleSpeechRate = () => {
    setSpeechRate((prev) => (prev === 1.0 ? 1.25 : prev === 1.25 ? 0.75 : 1.0));
  };

  const getLangDir = (code: LanguageCode): "ltr" | "rtl" => (code === "ur" ? "rtl" : "ltr");

  const startPlaybackForMessage = (msgId: string, opts: { audioUrl?: string | null; text: string; lang: LanguageCode }) => {
    setPlayingMessageId(msgId);
    playAssistantAudio(
      {
        audioUrl: opts.audioUrl,
        text: opts.text,
        lang: opts.lang,
        rate: speechRate,
      },
      () => {
        setPlayingMessageId((curr) => (curr === msgId ? null : curr));
      }
    );
  };

  const handleStopAudio = () => {
    stopAllPlayback();
    setPlayingMessageId(null);
  };

  const handleNewChat = () => {
    abortRef.current?.abort();
    handleStopAudio();
    setMessages([]);
    setConversationId(null);
    setErrorBanner("");
    setSidebarOpen(false);
    inputRef.current?.focus();
  };

  const handleLoadConversation = async (conv: any) => {
    abortRef.current?.abort();
    handleStopAudio();
    setErrorBanner("");
    setSidebarOpen(false);
    try {
      const msgs = await fetchConversationMessages(conv.id);
      setConversationId(conv.id);
      if (conv.input_lang) setInputLang(conv.input_lang);
      if (conv.output_lang) setOutputLang(conv.output_lang);
      if (conv.domain === "translate") {
        setMode("translate");
      } else {
        setMode("ask");
        if (conv.domain) setTopicFilter(conv.domain);
      }
      setMessages(msgs);
    } catch {
      setErrorBanner("Could not open saved conversation.");
    }
  };

  const runStreamedResponse = async (
    inputMode: "text" | "voice",
    payload: { text?: string; audioBlob?: Blob; overrideLang?: LanguageCode }
  ) => {
    const activeInputLang = payload.overrideLang ?? inputLang;
    setErrorBanner("");
    setIsStreaming(true);
    handleStopAudio();

    const userMsgId = `u-${Date.now()}`;
    const assistantMsgId = `a-${Date.now()}`;

    setMessages((prev) => [
      ...prev,
      {
        id: userMsgId,
        role: "user",
        input_mode: inputMode,
        input_lang: activeInputLang,
        output_lang: outputLang,
        content: inputMode === "text" && payload.text ? payload.text : "...",
        citations: [],
      },
      {
        id: assistantMsgId,
        role: "assistant",
        input_mode: inputMode,
        input_lang: activeInputLang,
        output_lang: outputLang,
        content: "",
        citations: [],
      },
    ]);

    const handlers = {
      onMeta: (meta: any) => {
        setConversationId(meta.conversation_id);
        setMessages((prev) =>
          prev.map((m) => {
            if (m.id === userMsgId && meta.transcript) {
              return {
                ...m,
                content: meta.transcript,
                transcript_confidence: meta.transcript_confidence,
              };
            }
            if (m.id === assistantMsgId) {
              return {
                ...m,
                citations: meta.citations ?? [],
                safety_alert: meta.safety_alert ?? null,
              };
            }
            return m;
          })
        );
      },
      onToken: (delta: string, engineMode: string) => {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId ? { ...m, content: m.content + delta, engine_mode: engineMode } : m
          )
        );
      },
      onAudio: (audio: any) => {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  audio_url: audio.audio_url,
                  clean_text_for_tts: audio.clean_text,
                  browser_tts_fallback: audio.browser_tts_fallback,
                }
              : m
          )
        );
        if (ttsEnabled) {
          startPlaybackForMessage(assistantMsgId, {
            audioUrl: audio.audio_url,
            text: audio.clean_text,
            lang: outputLang,
          });
        }
      },
      onDone: (done: any) => {
        const finalId = done.message?.id ?? assistantMsgId;
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  id: finalId,
                  content: done.full_text || m.content,
                  engine_mode: done.engine_mode,
                }
              : m
          )
        );
        setPlayingMessageId((curr) => (curr === assistantMsgId ? finalId : curr));
        void refreshStatus();
      },
    };

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      if (inputMode === "text" && payload.text) {
        await streamTextQuery(
          {
            text: payload.text,
            conversation_id: conversationId,
            input_lang: activeInputLang,
            output_lang: outputLang,
            domain: effectiveDomain,
            tts_enabled: ttsEnabled,
            signal: controller.signal,
          },
          handlers
        );
      } else if (inputMode === "voice" && payload.audioBlob) {
        await streamVoiceQuery(
          {
            audioBlob: payload.audioBlob,
            conversation_id: conversationId,
            input_lang: activeInputLang,
            output_lang: outputLang,
            domain: effectiveDomain,
            tts_enabled: ttsEnabled,
            signal: controller.signal,
          },
          handlers
        );
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        setMessages((prev) =>
          prev.map((m) => (m.id === assistantMsgId && !m.content ? { ...m, content: "(Stopped)" } : m))
        );
      } else {
        const msg = err instanceof Error ? err.message : "Something went wrong. Please try again.";
        setErrorBanner(msg);
        setMessages((prev) => prev.filter((m) => m.id !== assistantMsgId && !(inputMode === "voice" && m.id === userMsgId)));
      }
    } finally {
      abortRef.current = null;
      setIsStreaming(false);
    }
  };

  const handleSendText = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const text = draftText.trim();
    if (!text || isStreaming) return;
    unlockAudioPlayback();
    setDraftText("");
    await runStreamedResponse("text", { text });
  };

  const handleToggleMic = async () => {
    unlockAudioPlayback();
    if (isRecording) {
      setIsRecording(false);
      try {
        const wavBlob = recorderRef.current?.stop();
        if (wavBlob) {
          await runStreamedResponse("voice", { audioBlob: wavBlob });
        }
      } catch (err) {
        setErrorBanner(err instanceof Error ? err.message : "Could not process audio.");
      }
      return;
    }

    setErrorBanner("");
    handleStopAudio();
    try {
      const rec = new WavMicRecorder();
      await rec.start();
      recorderRef.current = rec;
      setIsRecording(true);
    } catch {
      setErrorBanner("Microphone permission is needed to speak. You can still type below.");
    }
  };

  const handleStarterClick = (text: string) => {
    if (isStreaming || isRecording) return;
    unlockAudioPlayback();
    void runStreamedResponse("text", { text, overrideLang: inputLang });
  };

  const handleFeedback = (msgId: string, rating: "up" | "down", lang: LanguageCode) => {
    setFeedbackMap((prev) => ({ ...prev, [msgId]: rating }));
    void sendFeedback(msgId, rating, effectiveDomain, lang);
  };

  const activeAskDomain: Exclude<DomainCode, "translate"> =
    topicFilter === "translate" ? "general" : topicFilter;
  const starterList =
    mode === "translate"
      ? TRANSLATE_PROMPTS_BY_LANG[inputLang]
      : PROMPTS_BY_LANG[inputLang][activeAskDomain];

  return (
    <div className={`dashboard-shell theme-${theme}`} data-theme={theme}>
      <a href="#main-content" className="skip-link visually-hidden">
        Skip to main content
      </a>

      <header className="top-bar">
        <div className="brand-block">
          <button
            type="button"
            className="icon-btn mobile-menu-btn"
            aria-label={t.menu}
            aria-expanded={sidebarOpen}
            onClick={() => setSidebarOpen((v) => !v)}
          >
            {sidebarOpen ? <X size={18} aria-hidden="true" /> : <Menu size={18} aria-hidden="true" />}
          </button>

          <div className="brand-mark" aria-hidden="true">
            <Sparkles size={20} />
          </div>
          <div>
            <h1 className="app-title">Offline Regional Voice &amp; Text AI</h1>
            <span className="status-inline">
              {browserOnline ? <Wifi size={13} aria-hidden="true" /> : <WifiOff size={13} aria-hidden="true" />}
              <span>{browserOnline ? t.online : t.offline}</span>
            </span>
          </div>
        </div>

        <div className="header-actions">
          <button
            type="button"
            className="icon-btn"
            aria-label={theme === "light" ? "Switch to dark theme" : "Switch to bright theme"}
            onClick={() => setTheme((curr) => (curr === "light" ? "dark" : "light"))}
            title={theme === "light" ? "Dark mode" : "Bright mode"}
          >
            {theme === "light" ? <Moon size={17} aria-hidden="true" /> : <Sun size={17} aria-hidden="true" />}
          </button>

          <button type="button" className="secondary-btn" onClick={handleNewChat}>
            <Plus size={16} aria-hidden="true" />
            <span>{t.newChat}</span>
          </button>

          <button
            type="button"
            className="secondary-btn"
            onClick={() => setDialogOpen(true)}
            aria-label="Open offline settings and updates"
          >
            <Settings size={16} aria-hidden="true" />
            <span>{t.settings}</span>
            {pendingSync > 0 && <span className="count-dot">{pendingSync}</span>}
          </button>
        </div>
      </header>

      <div className="dashboard-body">
        <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`} aria-label="Topics and history">
          <div className="offline-hero-card">
            <div className="offline-hero-title">
              <ShieldCheck size={18} aria-hidden="true" />
              <span>{t.offlineBadgeTitle}</span>
            </div>
            <p className="offline-hero-desc">{t.offlineBadgeDesc}</p>
            <div className="hero-stat-pill">
              <BookOpen size={14} aria-hidden="true" />
              <span>
                {savedGuidesCount} {t.savedGuidesLabel}
              </span>
            </div>
          </div>

          <nav className="sidebar-section" aria-label="Topics">
            <h2 className="sidebar-heading">{t.topicsHeading}</h2>
            <div className="topic-stack">
              {TOPIC_CARDS.map((card) => {
                const selected = mode === "ask" && topicFilter === card.id;
                return (
                  <button
                    key={card.id}
                    type="button"
                    className={`sidebar-topic-btn ${selected ? "sidebar-topic-active" : ""}`}
                    aria-pressed={selected}
                    onClick={() => {
                      setMode("ask");
                      setTopicFilter(card.id);
                      setSidebarOpen(false);
                    }}
                  >
                    <TopicIcon id={card.id} />
                    <div className="sidebar-topic-text">
                      <div className="sidebar-topic-title">{card.labels[inputLang]}</div>
                      <div className="sidebar-topic-desc">{card.descs[inputLang]}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          </nav>

          <section className="sidebar-section" aria-label="Recent chats">
            <h2 className="sidebar-heading">{t.recentHeading}</h2>
            {conversations.length === 0 ? (
              <p className="muted-text">{t.noRecent}</p>
            ) : (
              <div className="recent-list">
                {conversations.map((conv) => (
                  <button
                    key={conv.id}
                    type="button"
                    className={`recent-item ${conversationId === conv.id ? "recent-item-active" : ""}`}
                    onClick={() => void handleLoadConversation(conv)}
                  >
                    <Clock size={14} aria-hidden="true" />
                    <span className="recent-title">{conv.title}</span>
                  </button>
                ))}
              </div>
            )}
          </section>
        </aside>

        <main id="main-content" tabIndex={-1} className="main-workspace">
          <section className="controls-strip" aria-label="Mode, languages, and voice">
            <div className="mode-switch" role="group" aria-label="Assistant mode">
              <button
                type="button"
                className={`mode-btn ${mode === "ask" ? "mode-btn-active" : ""}`}
                aria-pressed={mode === "ask"}
                onClick={() => setMode("ask")}
              >
                <MessageCircle size={16} aria-hidden="true" />
                <span>{t.askMode}</span>
              </button>
              <button
                type="button"
                className={`mode-btn ${mode === "translate" ? "mode-btn-active" : ""}`}
                aria-pressed={mode === "translate"}
                onClick={() => {
                  setMode("translate");
                  if (inputLang === outputLang) {
                    setOutputLang(inputLang === "en" ? "hi" : "en");
                  }
                }}
              >
                <Languages size={16} aria-hidden="true" />
                <span>{t.translateMode}</span>
              </button>
            </div>

            <div className="lang-pair">
              <div className="select-group">
                <label htmlFor="input-lang-select">{t.yourLang}</label>
                <select
                  id="input-lang-select"
                  value={inputLang}
                  onChange={(e) => {
                    const next = e.target.value as LanguageCode;
                    const prevIn = inputLang;
                    setInputLang(next);
                    if (mode === "ask" && outputLang === prevIn) {
                      setOutputLang(next);
                    }
                  }}
                >
                  {LANGUAGE_OPTIONS.map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.native} ({l.label})
                    </option>
                  ))}
                </select>
              </div>

              <button
                type="button"
                className="icon-btn swap-btn"
                onClick={swapLanguages}
                aria-label="Swap languages"
              >
                <ArrowLeftRight size={17} aria-hidden="true" />
              </button>

              <div className="select-group">
                <label htmlFor="output-lang-select">{t.replyLang}</label>
                <select
                  id="output-lang-select"
                  value={outputLang}
                  onChange={(e) => setOutputLang(e.target.value as LanguageCode)}
                >
                  {LANGUAGE_OPTIONS.map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.native} ({l.label})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="audio-controls">
              <button
                type="button"
                className={`toggle-btn ${ttsEnabled ? "toggle-btn-on" : ""}`}
                aria-pressed={ttsEnabled}
                onClick={() => {
                  if (ttsEnabled) handleStopAudio();
                  setTtsEnabled((v) => !v);
                }}
              >
                {ttsEnabled ? <Volume2 size={16} aria-hidden="true" /> : <VolumeX size={16} aria-hidden="true" />}
                <span>{ttsEnabled ? t.voiceOn : t.voiceOff}</span>
              </button>

              <button
                type="button"
                className="secondary-btn speed-pill"
                onClick={cycleSpeechRate}
                aria-label={`Change voice speed, currently ${speechRate}x`}
              >
                {speechRate}x
              </button>
            </div>
          </section>

          {errorBanner && (
            <div className="error-banner" role="alert">
              <AlertTriangle size={18} aria-hidden="true" />
              <span>{errorBanner}</span>
            </div>
          )}

          <section className="chat-area" aria-label="Conversation">
            {messages.length === 0 ? (
              <div className="empty-state" lang={inputLang} dir={getLangDir(inputLang)}>
                <h2>{mode === "translate" ? t.translateTitle : t.welcomeTitle}</h2>
                <p className="muted-text">{mode === "translate" ? t.translateHint : t.welcomeHint}</p>

                <div className="starter-grid">
                  {starterList.map((item, idx) => (
                    <button
                      key={idx}
                      type="button"
                      className="starter-chip"
                      lang={inputLang}
                      dir={getLangDir(inputLang)}
                      onClick={() => handleStarterClick(item.text)}
                    >
                      <span className="starter-tag">{item.tag}</span>
                      <span className="starter-text">{item.text}</span>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="message-list">
                {messages.map((msg) => {
                  const msgLang = msg.role === "user" ? msg.input_lang : msg.output_lang;
                  const isWaitingPlaceholder = msg.role === "assistant" && !msg.content;
                  const isVoicePlaceholder = msg.role === "user" && msg.content === "...";
                  const isPlayingThis = playingMessageId === msg.id;
                  const givenFeedback = feedbackMap[msg.id];

                  return (
                    <article
                      key={msg.id}
                      className={`msg-bubble ${msg.role === "user" ? "msg-user" : "msg-assistant"}`}
                      lang={msgLang}
                      dir={getLangDir(msgLang)}
                    >
                      {msg.safety_alert && (
                        <div className="urgent-alert" role="alert">
                          <div className="urgent-alert-title">
                            <AlertTriangle size={18} aria-hidden="true" />
                            <strong>{msg.safety_alert.title}</strong>
                          </div>
                          <p>{msg.safety_alert.message}</p>
                        </div>
                      )}

                      {isWaitingPlaceholder ? (
                        <div className="typing-dots" aria-label={t.thinkingNote}>
                          <span />
                          <span />
                          <span />
                          <span className="typing-label">{t.thinkingNote}</span>
                        </div>
                      ) : isVoicePlaceholder ? (
                        <div className="typing-dots">
                          <span />
                          <span />
                          <span />
                        </div>
                      ) : (
                        <div className="msg-text">{msg.content.replace(/\*\*/g, "")}</div>
                      )}

                      {msg.role === "user" && msg.input_mode === "voice" && !isVoicePlaceholder && (
                        <div className="msg-meta-row">
                          <button
                            type="button"
                            className="mini-btn"
                            onClick={() => {
                              setDraftText(msg.content);
                              setKeyboardLang(msg.input_lang);
                              setKeyboardOpen(true);
                              requestAnimationFrame(() => inputRef.current?.focus());
                            }}
                          >
                            <Pencil size={13} aria-hidden="true" />
                            {t.fixWords}
                          </button>
                        </div>
                      )}

                      {msg.role === "assistant" && msg.content && (
                        <div className="msg-footer">
                          {msg.citations.length > 0 && (
                            <div className="citations-row">
                              <BookOpen size={14} aria-hidden="true" />
                              <span>
                                {t.fromGuide} {msg.citations.map((c) => c.title).slice(0, 2).join(" • ")}
                              </span>
                            </div>
                          )}

                          <div className="msg-actions">
                            {isPlayingThis ? (
                              <button type="button" className="mini-btn mini-btn-active" onClick={handleStopAudio}>
                                <Square size={12} aria-hidden="true" />
                                {t.stop}
                              </button>
                            ) : isStreaming && ttsEnabled && !msg.audio_url && !msg.browser_tts_fallback && msg.id === messages[messages.length - 1]?.id ? (
                              <span className="mini-btn" aria-live="polite">
                                <Volume2 size={14} aria-hidden="true" />
                                {msg.output_lang === "bn"
                                  ? "ভয়েস তৈরি হচ্ছে..."
                                  : msg.output_lang === "hi"
                                    ? "आवाज़ तैयार हो रही है..."
                                    : msg.output_lang === "ur"
                                      ? "آواز تیار ہو رہی ہے..."
                                      : "Preparing voice..."}
                              </span>
                            ) : (
                              <button
                                type="button"
                                className="mini-btn"
                                onClick={() =>
                                  startPlaybackForMessage(msg.id, {
                                    audioUrl: msg.audio_url,
                                    text: msg.clean_text_for_tts || msg.content,
                                    lang: msg.output_lang,
                                  })
                                }
                              >
                                <Volume2 size={14} aria-hidden="true" />
                                {t.listen}
                              </button>
                            )}

                            <button
                              type="button"
                              className={`mini-btn ${givenFeedback === "up" ? "mini-btn-active" : ""}`}
                              aria-label="Helpful"
                              onClick={() => handleFeedback(msg.id, "up", msg.output_lang)}
                            >
                              {givenFeedback === "up" ? <Check size={14} aria-hidden="true" /> : <ThumbsUp size={14} aria-hidden="true" />}
                              {givenFeedback === "up" && <span>{t.thanks}</span>}
                            </button>

                            <button
                              type="button"
                              className={`mini-btn ${givenFeedback === "down" ? "mini-btn-active" : ""}`}
                              aria-label="Needs improvement"
                              onClick={() => handleFeedback(msg.id, "down", msg.output_lang)}
                            >
                              <ThumbsDown size={14} aria-hidden="true" />
                            </button>
                          </div>
                        </div>
                      )}
                    </article>
                  );
                })}
                <div ref={chatEndRef} />
              </div>
            )}
          </section>

          {isRecording && (
            <div className="recording-banner" role="status" aria-live="polite">
              <span className="pulse-dot" aria-hidden="true" />
              <span>{t.listeningNote}</span>
            </div>
          )}

          {keyboardOpen && (
            <VirtualKeyboard
              lang={keyboardLang}
              onChangeLang={setKeyboardLang}
              onInsert={(ch) => {
                const el = inputRef.current;
                const start = el?.selectionStart ?? draftText.length;
                const end = el?.selectionEnd ?? draftText.length;
                const next = draftText.slice(0, start) + ch + draftText.slice(end);
                const nextPos = start + ch.length;
                setDraftText(next);
                requestAnimationFrame(() => {
                  if (!inputRef.current) return;
                  inputRef.current.focus();
                  inputRef.current.setSelectionRange(nextPos, nextPos);
                });
              }}
              onBackspace={() => {
                const el = inputRef.current;
                const start = el?.selectionStart ?? draftText.length;
                const end = el?.selectionEnd ?? draftText.length;
                let next = draftText;
                let nextPos = start;
                if (start !== end) {
                  next = draftText.slice(0, start) + draftText.slice(end);
                } else if (start > 0) {
                  const beforeChars = [...draftText.slice(0, start)];
                  beforeChars.pop();
                  const updatedBefore = beforeChars.join("");
                  next = updatedBefore + draftText.slice(end);
                  nextPos = updatedBefore.length;
                }
                setDraftText(next);
                requestAnimationFrame(() => {
                  if (!inputRef.current) return;
                  inputRef.current.focus();
                  inputRef.current.setSelectionRange(nextPos, nextPos);
                });
              }}
              onClear={() => {
                setDraftText("");
                requestAnimationFrame(() => inputRef.current?.focus());
              }}
              onClose={() => setKeyboardOpen(false)}
            />
          )}

          <form className="input-dock" onSubmit={handleSendText}>
            <button
              type="button"
              className={`mic-btn ${isRecording ? "mic-btn-recording" : ""}`}
              aria-pressed={isRecording}
              aria-label={isRecording ? t.stopSend : t.speak}
              onClick={handleToggleMic}
              disabled={isStreaming}
            >
              {isRecording ? <MicOff size={20} aria-hidden="true" /> : <Mic size={20} aria-hidden="true" />}
              <span>{isRecording ? t.stopSend : t.speak}</span>
            </button>

            {isRecording && (
              <button
                type="button"
                className="secondary-btn"
                onClick={() => {
                  recorderRef.current?.cancel();
                  setIsRecording(false);
                }}
              >
                {t.cancel}
              </button>
            )}

            <label htmlFor="query-text-input" className="visually-hidden">
              {t.placeholderAsk}
            </label>
            <input
              ref={inputRef}
              id="query-text-input"
              type="text"
              className="text-input"
              dir={getLangDir(inputLang)}
              value={draftText}
              onChange={(e) => setDraftText(e.target.value)}
              placeholder={mode === "translate" ? t.placeholderTranslate : t.placeholderAsk}
              disabled={isStreaming || isRecording}
            />

            <button
              type="button"
              className={`icon-btn ${keyboardOpen ? "vkbd-toggle-active" : ""}`}
              aria-label="Toggle 4-language keyboard"
              aria-pressed={keyboardOpen}
              title="4-Language Keyboard (हिन्दी / বাংলা / اردو / EN)"
              onClick={() => {
                setKeyboardOpen((v) => !v);
                requestAnimationFrame(() => inputRef.current?.focus());
              }}
              disabled={isStreaming || isRecording}
            >
              <Keyboard size={18} aria-hidden="true" />
            </button>

            {isStreaming ? (
              <button
                type="button"
                className="mic-btn mic-btn-recording"
                onClick={() => {
                  abortRef.current?.abort();
                  handleStopAudio();
                }}
              >
                <Square size={16} aria-hidden="true" />
                <span>{t.stop}</span>
              </button>
            ) : (
              <button type="submit" className="send-btn" disabled={isRecording || !draftText.trim()}>
                <Send size={18} aria-hidden="true" />
                <span>{t.send}</span>
              </button>
            )}
          </form>
        </main>
      </div>

      <DiagnosticsDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        onProfileChanged={() => void refreshStatus()}
      />
    </div>
  );
}

export default App;
