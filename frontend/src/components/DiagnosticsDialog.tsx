import { useEffect, useId, useRef, useState } from "react";
import { Download, RefreshCw, Upload, X, CheckCircle2, AlertTriangle, SlidersHorizontal } from "lucide-react";
import {
  fetchDiagnostics,
  fetchSyncStatus,
  importKbPack,
  switchProfile,
  triggerSyncNow,
  type StorageProfile,
} from "../api/client";

interface DiagnosticsDialogProps {
  open: boolean;
  onClose: () => void;
  onProfileChanged: () => void;
}

const FRIENDLY_MODE_DETAILS: Record<StorageProfile, { title: string; desc: string }> = {
  light: {
    title: "Smart AI Mode (Recommended)",
    desc: "Full answers, voice listening, speaking, and translation offline.",
  },
  micro: {
    title: "Fast Saved-Card Mode",
    desc: "Extra-light mode that opens verified saved guides instantly without AI.",
  },
  full: {
    title: "Deep Laptop Mode",
    desc: "Larger AI model for heavy laptops with extra memory.",
  },
};

export function DiagnosticsDialog({ open, onClose, onProfileChanged }: DiagnosticsDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const titleId = useId();
  const [diag, setDiag] = useState<any>(null);
  const [syncData, setSyncData] = useState<any>(null);
  const [statusMsg, setStatusMsg] = useState<string>("");
  const [busy, setBusy] = useState(false);

  const loadData = async () => {
    try {
      const [d, s] = await Promise.all([fetchDiagnostics(), fetchSyncStatus()]);
      setDiag(d);
      setSyncData(s);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Could not load settings.");
    }
  };

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (open && !dialog.open) {
      dialog.showModal();
      void loadData();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || "closedBy" in HTMLDialogElement.prototype) return;

    const isOutside = (e: PointerEvent) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };

    let pressedOutside = false;
    const onDown = (e: PointerEvent) => {
      pressedOutside = isOutside(e);
    };
    const onUp = (e: PointerEvent) => {
      if (pressedOutside && isOutside(e)) dialog.close();
    };
    dialog.addEventListener("pointerdown", onDown);
    dialog.addEventListener("pointerup", onUp);
    return () => {
      dialog.removeEventListener("pointerdown", onDown);
      dialog.removeEventListener("pointerup", onUp);
    };
  }, []);

  const handleClose = () => {
    if (dialogRef.current) {
      dialogRef.current.returnValue = "";
    }
    onClose();
  };

  const handleProfileSwitch = async (profile: StorageProfile) => {
    setBusy(true);
    setStatusMsg("");
    try {
      await switchProfile(profile);
      setStatusMsg(`Switched to ${FRIENDLY_MODE_DETAILS[profile].title}.`);
      await loadData();
      onProfileChanged();
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Could not change mode.");
    } finally {
      setBusy(false);
    }
  };

  const handleSyncNow = async () => {
    setBusy(true);
    setStatusMsg("");
    try {
      const res = await triggerSyncNow();
      if (res.status === "offline") {
        setStatusMsg("No update server found right now. Your saved items stay safe on this device.");
      } else {
        setStatusMsg(`Done! Sent ${res.synced_events} saved note(s) and updated ${res.kb_updated} guide(s).`);
      }
      await loadData();
      onProfileChanged();
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Update check failed.");
    } finally {
      setBusy(false);
    }
  };

  const handlePackUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setStatusMsg("");
    try {
      const res = await importKbPack(file);
      setStatusMsg(`Added ${res.updated} new guide(s) from your file.`);
      await loadData();
      onProfileChanged();
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Could not load that guide file.");
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  };

  return (
    <dialog
      ref={dialogRef}
      className="settings-dialog"
      aria-labelledby={titleId}
      onClose={handleClose}
      {...({ closedby: "any" } as Record<string, string>)}
    >
      <div className="dialog-header">
        <h1 id={titleId} className="dialog-title">
          <SlidersHorizontal size={20} aria-hidden="true" />
          Offline Settings &amp; Updates
        </h1>
        <button type="button" className="icon-btn" onClick={handleClose} aria-label="Close settings" autoFocus>
          <X size={20} aria-hidden="true" />
        </button>
      </div>

      <div className="dialog-body">
        {statusMsg && (
          <div className="status-banner" role="status" aria-live="polite">
            {statusMsg}
          </div>
        )}

        <section className="dialog-section">
          <h2>Assistant Mode</h2>
          <div className="profile-grid">
            {(["light", "micro"] as StorageProfile[]).map((modeId) => {
              const active = diag?.active_profile?.id === modeId;
              const info = FRIENDLY_MODE_DETAILS[modeId];
              return (
                <button
                  key={modeId}
                  type="button"
                  disabled={busy}
                  aria-pressed={active}
                  onClick={() => handleProfileSwitch(modeId)}
                  className={`profile-card ${active ? "profile-card-active" : ""}`}
                >
                  <div className="profile-card-title">{info.title}</div>
                  <div className="profile-card-meta">{info.desc}</div>
                </button>
              );
            })}
          </div>
        </section>

        <section className="dialog-section">
          <h2>Ready on This Device</h2>
          <ul className="diag-list">
            <li>
              {diag?.ollama?.running && diag?.ollama?.target_model_ready ? (
                <CheckCircle2 size={16} aria-hidden="true" className="ok-icon" />
              ) : (
                <AlertTriangle size={16} aria-hidden="true" className="warn-icon" />
              )}
              <span>
                <strong>Smart Answers:</strong>{" "}
                {diag?.ollama?.running && diag?.ollama?.target_model_ready ? "Ready offline" : "Using saved guides only"}
              </span>
            </li>
            <li>
              {diag?.stt?.available ? (
                <CheckCircle2 size={16} aria-hidden="true" className="ok-icon" />
              ) : (
                <AlertTriangle size={16} aria-hidden="true" className="warn-icon" />
              )}
              <span>
                <strong>Voice Listening:</strong> {diag?.stt?.available ? "Ready offline" : "Not available (use typing)"}
              </span>
            </li>
            <li>
              <CheckCircle2 size={16} aria-hidden="true" className="ok-icon" />
              <span>
                <strong>Voice Speaking:</strong> Ready in Hindi, English, Bengali &amp; Urdu
              </span>
            </li>
            <li>
              <CheckCircle2 size={16} aria-hidden="true" className="ok-icon" />
              <span>
                <strong>Saved Guides:</strong> {diag?.kb?.total_chunks ?? 0} helpful sections stored offline
              </span>
            </li>
          </ul>
        </section>

        <section className="dialog-section">
          <h2>Updates &amp; Offline Packs</h2>
          <p className="muted-text">
            Waiting to send when internet returns: <strong>{syncData?.outbox?.pending_total ?? 0}</strong> note(s).
            {syncData?.last_sync_at ? ` Last updated: ${new Date(syncData.last_sync_at).toLocaleString()}` : ""}
          </p>
          <div className="dialog-actions">
            <button type="button" className="primary-btn" onClick={handleSyncNow} disabled={busy}>
              <RefreshCw size={16} aria-hidden="true" />
              Check &amp; Send Updates
            </button>

            <label className="secondary-btn file-upload-label" htmlFor="usb-kb-upload">
              <Upload size={16} aria-hidden="true" />
              Load Guide Pack (USB / File)
              <input
                id="usb-kb-upload"
                type="file"
                accept=".json,application/json"
                onChange={handlePackUpload}
                disabled={busy}
                className="visually-hidden"
              />
            </label>

            <a
              className="secondary-btn"
              href="/api/export/feedback"
              download="offline-ai-feedback-report.json"
            >
              <Download size={16} aria-hidden="true" />
              Download Feedback Report
            </a>
          </div>
        </section>
      </div>
    </dialog>
  );
}
