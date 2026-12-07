// API client for the FastAPI backend.
//
// Expected backend contract — POST /api/analyze (multipart, field "file"):
// {
//   "verdict": "malicious" | "benign",
//   "confidence": 0.94,                       // 0..1, for the final verdict
//   "payload": { "raw": "https://...", "decode_method": "opencv" | "opencv_retry" | null },
//   "models": {
//     "feature": {
//       "name": "Random Forest", "label": "malicious", "probability": 0.91,   // P(malicious)
//       "top_features": [ { "name": "url_length", "importance": 0.18, "value": 87 } ]
//     },
//     "image": {
//       "name": "ResNet-50", "label": "malicious", "probability": 0.96,      // P(malicious)
//       "gradcam": "data:image/png;base64,..." | null
//     }
//   },
//   "elapsed_ms": 412
// }
//
// If the backend can't be reached, a clearly-labelled demo result is returned
// so the UI can be shown before the models are served.

const API_BASE = import.meta.env.VITE_API_BASE ?? "";
const ALLOW_DEMO = import.meta.env.VITE_DEMO_FALLBACK !== "false";

export async function analyzeQR(file) {
  const body = new FormData();
  body.append("file", file);

  try {
    const res = await fetch(`${API_BASE}/api/analyze`, { method: "POST", body });
    if (!res.ok) throw new Error(`Server responded ${res.status}`);
    const data = await res.json();
    return { ...data, demo: false };
  } catch (err) {
    if (!ALLOW_DEMO) throw err;
    return demoResult(file);
  }
}

// ---------------------------------------------------------------- demo mode

async function demoResult(file) {
  const raw = await tryDecodeInBrowser(file);
  const risk = heuristicRisk(raw, file);

  const featureP = clamp(risk + jitter(file.size, 1) * 0.08);
  const imageP = clamp(risk + jitter(file.size, 2) * 0.06);
  const combined = (featureP + imageP) / 2;
  const verdict = combined >= 0.5 ? "malicious" : "benign";

  return {
    verdict,
    confidence: verdict === "malicious" ? combined : 1 - combined,
    payload: { raw, decode_method: raw ? "browser" : null },
    models: {
      feature: {
        name: "Random Forest",
        label: featureP >= 0.5 ? "malicious" : "benign",
        probability: featureP,
        top_features: demoFeatures(raw),
      },
      image: {
        name: "ResNet-50",
        label: imageP >= 0.5 ? "malicious" : "benign",
        probability: imageP,
        gradcam: null,
      },
    },
    elapsed_ms: 380 + Math.round(Math.abs(jitter(file.size, 3)) * 200),
    demo: true,
  };
}

async function tryDecodeInBrowser(file) {
  if (!("BarcodeDetector" in window)) return null;
  try {
    const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
    const bitmap = await createImageBitmap(file);
    const codes = await detector.detect(bitmap);
    return codes[0]?.rawValue ?? null;
  } catch {
    return null;
  }
}

function heuristicRisk(raw, file) {
  if (!raw) return 0.55 + jitter(file.size, 4) * 0.1;
  let r = 0.12;
  if (/^http:\/\//i.test(raw)) r += 0.18;
  if (/\d{1,3}(\.\d{1,3}){3}/.test(raw)) r += 0.25;
  if (/(bit\.ly|tinyurl|t\.co|goo\.gl|is\.gd|cutt\.ly)/i.test(raw)) r += 0.2;
  if (/\.(xyz|top|tk|ml|ga|cf|gq|zip|click|rest)(\/|$)/i.test(raw)) r += 0.25;
  if (/(login|verify|update|secure|account|kyc|refund|reward|free)/i.test(raw)) r += 0.18;
  if (/@/.test(raw) && /^https?:/i.test(raw)) r += 0.15;
  if (raw.length > 90) r += 0.08;
  return clamp(r);
}

function demoFeatures(raw) {
  const len = raw?.length ?? 0;
  return [
    { name: "url_length", importance: 0.19, value: len },
    { name: "pixel_entropy", importance: 0.15, value: 0.92 },
    { name: "num_special_chars", importance: 0.13, value: (raw?.match(/[^\w]/g) || []).length },
    { name: "module_black_ratio", importance: 0.11, value: 0.48 },
    { name: "uses_https", importance: 0.09, value: /^https:/i.test(raw ?? "") ? 1 : 0 },
    { name: "edge_density", importance: 0.07, value: 0.31 },
  ];
}

function jitter(seed, salt) {
  const x = Math.sin(seed * 12.9898 + salt * 78.233) * 43758.5453;
  return (x - Math.floor(x)) * 2 - 1; // -1..1, deterministic per file
}

const clamp = (v) => Math.min(0.99, Math.max(0.01, v));
