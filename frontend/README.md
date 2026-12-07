# QR Sentinel — Frontend

React + Vite UI for *Image-Based and Feature-Based Detection of Malicious QR Codes*.

Screens: **Home** → **Analyse pop-up** (upload + live pipeline steps) → **Result** (verdict, model comparison, decoded payload, feature importance, Grad-CAM).

## Run

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Requests to `/api/*` are proxied to the FastAPI backend on `http://localhost:8000`.
If the backend isn't running, the UI falls back to clearly labelled **demo data**
(set `VITE_DEMO_FALLBACK=false` in `.env` to turn that off).

## Backend contract

`POST /api/analyze`, multipart form with field `file`. Response:

```json
{
  "verdict": "malicious",
  "confidence": 0.94,
  "payload": { "raw": "http://example.xyz/login", "decode_method": "opencv" },
  "models": {
    "feature": {
      "name": "Random Forest", "label": "malicious", "probability": 0.91,
      "top_features": [{ "name": "url_length", "importance": 0.18, "value": 87 }]
    },
    "image": {
      "name": "ResNet-50", "label": "malicious", "probability": 0.96,
      "gradcam": "data:image/png;base64,..."
    }
  },
  "elapsed_ms": 412
}
```

`probability` is always P(malicious). `gradcam` may be `null`.
`top_features` can come from `reports/feature_importance_rf.csv` plus the
sample's own feature values from `ml/extract_features.py`.

## Files

- `src/components/Home.jsx` — landing page
- `src/components/AnalyzeModal.jsx` — upload + scanning pop-up
- `src/components/Result.jsx` — result page
- `src/lib/api.js` — API client + demo fallback
- `src/lib/payload.js` — URL / UPI / Wi-Fi / text payload parsing
- `src/styles.css` — the whole theme (colours in `:root`)
