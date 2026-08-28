import cv2
import numpy as np


def shannon_entropy_image(gray):
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).flatten()
    hist = hist / (hist.sum() + 1e-9)
    hist = hist[hist > 0]
    return float(-(hist * np.log2(hist)).sum())


def extract_image_features(image_bgr, module_grid):
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    edges = cv2.Canny(gray, 100, 200)

    feats = {
        "img_width": w,
        "img_height": h,
        "black_pixel_ratio": float((binary == 0).mean()),
        "pixel_entropy": shannon_entropy_image(gray),
        "edge_density": float((edges > 0).mean()),
        "pixel_std": float(gray.std()),
        "pixel_mean": float(gray.mean()),
        "module_count": 0,
        "version_estimate": 0,
        "module_black_ratio": 0.0,
        "decode_success": 0,
    }

    if module_grid is not None and module_grid.size > 0:
        m = module_grid.shape[0]
        feats["module_count"] = int(m)
        feats["version_estimate"] = int(round((m - 17) / 4)) if m >= 21 else 0
        feats["module_black_ratio"] = float((module_grid < 128).mean())
        feats["decode_success"] = 1

    return feats