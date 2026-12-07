import { useCallback, useEffect, useRef, useState } from "react";
import { analyzeQR } from "../lib/api.js";

const STEPS = [
  "Preprocessing image",
  "Decoding payload",
  "Extracting visual & structural features",
  "Feature-based classifier",
  "CNN inference",
  "Composing explanation",
];
const STEP_MS = 520;
const ACCEPTED = ["image/png", "image/jpeg", "image/webp", "image/bmp"];

export default function AnalyzeModal({ onClose, onComplete }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [phase, setPhase] = useState("select"); // select | scanning | error
  const [step, setStep] = useState(0);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);

  const accept = useCallback((f) => {
    if (!f) return;
    if (!ACCEPTED.includes(f.type)) {
      setError("Please choose a PNG, JPG, WEBP or BMP image.");
      return;
    }
    setError("");
    setFile(f);
    setPreview((old) => {
      if (old) URL.revokeObjectURL(old);
      return URL.createObjectURL(f);
    });
  }, []);

  // Esc to close, Ctrl/Cmd+V to paste an image
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && phase !== "scanning" && onClose();
    const onPaste = (e) => {
      if (phase !== "select") return;
      const item = [...(e.clipboardData?.items || [])].find((i) => i.type.startsWith("image/"));
      if (item) accept(item.getAsFile());
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("paste", onPaste);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("paste", onPaste);
      document.body.style.overflow = "";
    };
  }, [phase, onClose, accept]);

  const run = async () => {
    if (!file) return;
    setPhase("scanning");
    setStep(0);

    let current = 0;
    const timer = setInterval(() => {
      current = Math.min(current + 1, STEPS.length - 1);
      setStep(current);
    }, STEP_MS);
    const minDuration = new Promise((r) => setTimeout(r, STEP_MS * STEPS.length));

    try {
      const [result] = await Promise.all([analyzeQR(file), minDuration]);
      clearInterval(timer);
      setStep(STEPS.length);
      await new Promise((r) => setTimeout(r, 420));
      onComplete({ result, imageUrl: preview, fileName: file.name });
    } catch (e) {
      clearInterval(timer);
      setError(e.message || "Analysis failed. Is the backend running?");
      setPhase("error");
    }
  };

  const reset = () => {
    setPhase("select");
    setStep(0);
    setError("");
  };

  return (
    <div
      className="modal-backdrop"
      onMouseDown={(e) => e.target === e.currentTarget && phase !== "scanning" && onClose()}
    >
      <div className="modal glass" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <div className="modal-head">
          <div>
            <p className="eyebrow">{phase === "scanning" ? "Analysing" : "New analysis"}</p>
            <h2 id="modal-title" className="modal-title">
              {phase === "scanning" ? "Reading the code…" : "Submit a QR code"}
            </h2>
          </div>
          {phase !== "scanning" && (
            <button className="icon-btn" onClick={onClose} aria-label="Close">✕</button>
          )}
        </div>

        {phase === "select" && (
          <>
            <div
              className={`dropzone ${dragging ? "dragging" : ""} ${preview ? "has-file" : ""}`}
              onClick={() => inputRef.current?.click()}
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragging(false);
                accept(e.dataTransfer.files?.[0]);
              }}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && inputRef.current?.click()}
            >
              {preview ? (
                <div className="dz-preview">
                  <img src={preview} alt="Selected QR code" />
                  <div className="dz-meta">
                    <span className="mono">{file.name}</span>
                    <span className="muted small">{(file.size / 1024).toFixed(1)} KB · click to replace</span>
                  </div>
                </div>
              ) : (
                <div className="dz-empty">
                  <span className="dz-icon">▦</span>
                  <p>Drop a QR image here</p>
                  <p className="muted small">or click to browse · paste with Ctrl+V</p>
                </div>
              )}
              <input
                ref={inputRef}
                type="file"
                accept={ACCEPTED.join(",")}
                hidden
                onChange={(e) => accept(e.target.files?.[0])}
              />
            </div>

            {error && <p className="form-error">{error}</p>}

            <div className="modal-foot">
              <span className="muted small">The image is analysed, never stored.</span>
              <button className="btn btn-gold" disabled={!file} onClick={run}>
                Analyse <span className="arrow">→</span>
              </button>
            </div>
          </>
        )}

        {phase === "scanning" && (
          <div className="scan-layout">
            <div className="scan-frame">
              <img src={preview} alt="QR code being analysed" />
              <div className="scan-beam" />
              <span className="corner tl" /><span className="corner tr" />
              <span className="corner bl" /><span className="corner br" />
            </div>
            <ol className="steps">
              {STEPS.map((label, i) => {
                const state = i < step ? "done" : i === step ? "active" : "pending";
                return (
                  <li key={label} className={`step ${state}`}>
                    <span className="step-dot">
                      {state === "done" ? "✓" : state === "active" ? <i className="spinner" /> : ""}
                    </span>
                    <span>{label}</span>
                  </li>
                );
              })}
            </ol>
            <div className="progress">
              <span style={{ width: `${(Math.min(step, STEPS.length) / STEPS.length) * 100}%` }} />
            </div>
          </div>
        )}

        {phase === "error" && (
          <div className="error-state">
            <p className="form-error">{error}</p>
            <div className="modal-foot">
              <button className="btn btn-ghost" onClick={onClose}>Close</button>
              <button className="btn btn-gold" onClick={reset}>Try again</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
