import { useState } from "react";
import { classifyPayload } from "../lib/payload.js";

const pct = (v) => `${Math.round(v * 100)}%`;

function ConfidenceRing({ value, tone }) {
  const r = 52;
  const c = 2 * Math.PI * r;
  return (
    <svg className={`ring ${tone}`} viewBox="0 0 120 120" aria-hidden="true">
      <circle cx="60" cy="60" r={r} className="ring-track" />
      <circle
        cx="60" cy="60" r={r}
        className="ring-value"
        strokeDasharray={c}
        strokeDashoffset={c * (1 - value)}
      />
      <text x="60" y="58" textAnchor="middle" className="ring-num">{Math.round(value * 100)}</text>
      <text x="60" y="78" textAnchor="middle" className="ring-unit">% confident</text>
    </svg>
  );
}

function ModelCard({ kind, model }) {
  const malicious = model.label === "malicious";
  return (
    <article className="model-card">
      <header>
        <p className="eyebrow">{kind}</p>
        <h3>{model.name}</h3>
      </header>
      <div className={`model-label ${malicious ? "bad" : "good"}`}>
        {malicious ? "Malicious" : "Benign"}
      </div>
      <div className="prob">
        <div className="prob-row">
          <span className="muted small">P(malicious)</span>
          <span className="mono">{model.probability.toFixed(3)}</span>
        </div>
        <div className="prob-bar">
          <span className={malicious ? "bad" : "good"} style={{ width: pct(model.probability) }} />
          <i className="threshold" title="Decision threshold 0.5" />
        </div>
      </div>
    </article>
  );
}

export default function Result({ analysis, onAnalyseAnother, onHome }) {
  const { result, imageUrl, fileName } = analysis;
  const [copied, setCopied] = useState(false);
  const malicious = result.verdict === "malicious";
  const tone = malicious ? "bad" : "good";
  const payload = classifyPayload(result.payload?.raw);
  const { feature, image } = result.models;
  const agree = feature.label === image.label;
  const topFeatures = [...(feature.top_features || [])].sort((a, b) => b.importance - a.importance).slice(0, 6);
  const maxImp = Math.max(...topFeatures.map((f) => f.importance), 0.0001);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(result.payload.raw);
      setCopied(true);
      setTimeout(() => setCopied(false), 1400);
    } catch { /* clipboard unavailable */ }
  };

  return (
    <div className="result">
      {/* ---------- Verdict hero ---------- */}
      <section className={`verdict ${tone}`}>
        <div className="verdict-thumb">
          <img src={imageUrl} alt={fileName} />
        </div>
        <div className="verdict-copy">
          <p className="eyebrow">
            Verdict {result.demo && <span className="badge">Demo data</span>}
          </p>
          <h1 className="verdict-word">
            <span className="verdict-glyph">{malicious ? "⚠" : "✓"}</span>
            {malicious ? "Malicious" : "Benign"}
          </h1>
          <p className="lede">
            {malicious
              ? "This code shows signs of a phishing or harmful destination. Do not scan it or open its contents."
              : "Neither verdict is a guarantee. Check the address below before opening it."}
          </p>
          <div className="verdict-meta">
            <span>{agree ? "Both models agree" : "Models disagree — verdict from combined score"}</span>
            <span className="dot">·</span>
            <span className="mono">{result.elapsed_ms} ms</span>
            <span className="dot">·</span>
            <span className="mono muted">{fileName}</span>
          </div>
        </div>
        <ConfidenceRing value={result.confidence} tone={tone} />
      </section>

      {/* ---------- Model comparison ---------- */}
      <section className="compare">
        <ModelCard kind="Feature-based · classical ML" model={feature} />
        <div className={`compare-divider ${agree ? "agree" : "disagree"}`}>
          <span>{agree ? "=" : "≠"}</span>
        </div>
        <ModelCard kind="Image-based · deep learning" model={image} />
      </section>

      {/* ---------- Decoded content ---------- */}
      <section className="panel">
        <div className="panel-head">
          <div>
            <p className="eyebrow">Decoded content</p>
            <h2 className="panel-title">{payload.label}</h2>
          </div>
          {result.payload?.raw && (
            <button className="btn btn-ghost btn-sm" onClick={copy}>{copied ? "Copied" : "Copy"}</button>
          )}
        </div>
        {result.payload?.raw ? (
          <>
            <pre className={`payload-raw ${tone}`}>{result.payload.raw}</pre>
            {payload.fields.length > 0 && (
              <dl className="payload-fields">
                {payload.fields.map(([k, v]) => (
                  <div key={k}><dt>{k}</dt><dd className="mono">{v}</dd></div>
                ))}
              </dl>
            )}
            {malicious && payload.type === "url" && (
              <p className="caution small">Links are shown as text only and are never opened.</p>
            )}
          </>
        ) : (
          <p className="muted">
            The payload could not be decoded. The image-based model still assessed the code from its visual structure.
          </p>
        )}
      </section>

      {/* ---------- Why flagged ---------- */}
      <section className="why">
        <div className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Why {malicious ? "flagged" : "cleared"}?</p>
              <h2 className="panel-title">Feature importance</h2>
            </div>
          </div>
          <ul className="importance">
            {topFeatures.map((f) => (
              <li key={f.name}>
                <div className="imp-row">
                  <span className="mono">{f.name}</span>
                  <span className="muted small mono">
                    {typeof f.value === "number" ? +f.value.toFixed(3) : f.value}
                  </span>
                </div>
                <div className="imp-bar"><span style={{ width: `${(f.importance / maxImp) * 100}%` }} /></div>
              </li>
            ))}
          </ul>
        </div>

        <div className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Where the network looked</p>
              <h2 className="panel-title">Grad-CAM</h2>
            </div>
          </div>
          <div className="gradcam">
            <img src={image.gradcam || imageUrl} alt="Grad-CAM attention map" />
            {!image.gradcam && <div className="gradcam-placeholder"><span>Heatmap appears when the CNN backend is connected</span></div>}
          </div>
          <div className="gradcam-scale">
            <span className="muted small">low attention</span>
            <i />
            <span className="muted small">high</span>
          </div>
        </div>
      </section>

      <section className="result-actions">
        <button className="btn btn-gold" onClick={onAnalyseAnother}>
          Analyse another <span className="arrow">→</span>
        </button>
        <button className="btn btn-ghost" onClick={onHome}>Back to home</button>
      </section>
    </div>
  );
}
