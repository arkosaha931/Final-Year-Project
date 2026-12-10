import os
os.environ["KERAS_BACKEND"] = "torch"  # must be set before keras is imported

import io
import re
import time
from pathlib import Path

import cv2
import joblib
import keras
import numpy as np
import qrcode
import tensorflow as tf
from fastapi import FastAPI, File, HTTPException, UploadFile

from cnn_dataset import IMG_SIZE
from decode_qr import decode_qr
from image_features import extract_image_features
from url_features import clean_payload, extract_url_features

MODEL_DIR = Path(__file__).parent / "models"
MAX_LEN = 35  # must match make_clean_dataset.py
MAX_UPLOAD = 5 * 1024 * 1024

feature_model = joblib.load(MODEL_DIR / "best_feature_model.joblib")
scaler = joblib.load(MODEL_DIR / "feature_scaler.joblib")
columns = joblib.load(MODEL_DIR / "feature_columns.joblib")
cnn = keras.models.load_model(MODEL_DIR / "cnn_final.keras")

app = FastAPI(title="QR Sentinel")


def is_web_link(text):
    if re.match(r"(?i)^https?://\S+", text):
        return True
    if re.match(r"(?i)^[a-z][a-z0-9+.\-]*:(?!\d)", text):  # upi:, WIFI:, mailto: ...
        return False
    return bool(re.match(r"^[^\s/?#]+\.[^\s/?#]+([/?#]\S*)?$", text))


def normalise_url(url):  # same steps as make_clean_dataset.py
    url = url.removesuffix("...")
    url = re.sub(r"^https?://", "", url, flags=re.I)
    url = re.sub(r"^www\.", "", url, flags=re.I)
    return url[:MAX_LEN].rstrip("/")


def make_qr_png(text):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
    qr.add_data(text)
    qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image().save(buf, format="PNG")
    return buf.getvalue()


def to_array(data):
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


def predict_features(image, module_grid, payload):
    feats = extract_image_features(image, module_grid)
    feats.update(extract_url_features(payload))
    x = scaler.transform(np.array([[feats[c] for c in columns]], dtype=float))

    # Explain this prediction: set one feature at a time to its training average
    # (0 after scaling) and measure how far the score moves.
    variants = np.repeat(x, len(columns) + 1, axis=0)
    for i in range(len(columns)):
        variants[i + 1, i] = 0.0
    probs = feature_model.predict_proba(variants)[:, 1]
    effects = probs[0] - probs[1:]

    top = sorted(zip(columns, effects), key=lambda t: -abs(t[1]))[:6]
    explanation = [
        {"name": f"{c} ({'raises' if e > 0 else 'lowers'} risk)",
         "importance": float(abs(e)), "value": float(feats[c])}
        for c, e in top if e != 0
    ]
    return float(probs[0]), explanation


def predict_image(png):
    img = tf.image.decode_png(png, channels=1)
    img = tf.image.resize(img, [IMG_SIZE, IMG_SIZE]) / 255.0
    return float(cnn.predict(img.numpy()[None], verbose=0)[0, 0])


def label(p):
    return "malicious" if p >= 0.5 else "benign"


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)):
    start = time.perf_counter()
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "Image is larger than 5 MB.")

    upload = to_array(data) if data else None
    if upload is None:
        raise HTTPException(400, "That file is not a readable image.")

    decoded = decode_qr(upload)
    if not decoded["payload"]:
        raise HTTPException(422, "Could not read a QR code in this image. Try a sharper, straighter one.")

    link = clean_payload(decoded["payload"])
    if not is_web_link(link):
        raise HTTPException(422, "This QR code is not a web link. The models were only trained on links, so no verdict is given.")

    # Rebuild the QR code the same way the training images were built
    png = make_qr_png(normalise_url(link))
    image = to_array(png)
    rebuilt = decode_qr(image)

    p_feature, explanation = predict_features(image, rebuilt["module_grid"], rebuilt["payload"])
    p_image = predict_image(png)
    p = (p_feature + p_image) / 2

    return {
        "verdict": label(p),
        "confidence": p if p >= 0.5 else 1 - p,
        "payload": {"raw": decoded["payload"], "decode_method": decoded["decode_method"]},
        "models": {
            "feature": {
                "name": type(feature_model).__name__.replace("Classifier", ""),
                "label": label(p_feature), "probability": p_feature,
                "top_features": explanation,
            },
            "image": {"name": "Custom CNN", "label": label(p_image), "probability": p_image, "gradcam": None},
        },
        "elapsed_ms": round((time.perf_counter() - start) * 1000),
    }