import cv2

_detector = cv2.QRCodeDetector()


def _try_decode(image_bgr):
    payload, points, straight = _detector.detectAndDecode(image_bgr)
    module_grid = straight if straight is not None and straight.size > 0 else None
    return payload, module_grid


def decode_qr(image_bgr):
    """
    Returns:
      payload: str or None — the decoded text
      decode_method: 'opencv' | 'opencv_retry' | None
      module_grid: np.ndarray (MxM) or None — rectified module matrix
    """
    payload, module_grid = _try_decode(image_bgr)
    if payload:
        return {"payload": payload, "decode_method": "opencv", "module_grid": module_grid}

    # Retry on an upscaled, thresholded copy — helps with small/borderline QR renders
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    binary_bgr = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)

    payload, module_grid = _try_decode(binary_bgr)
    if payload:
        return {"payload": payload, "decode_method": "opencv_retry", "module_grid": module_grid}

    return {"payload": None, "decode_method": None, "module_grid": module_grid}