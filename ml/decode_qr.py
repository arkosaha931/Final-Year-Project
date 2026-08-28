import cv2
from pyzbar.pyzbar import decode as zbar_decode

_detector = cv2.QRCodeDetector()


def decode_qr(image_bgr):
    """
    Returns:
      payload: str or None — the decoded text
      decode_method: 'opencv' | 'pyzbar' | None
      module_grid: np.ndarray (MxM) or None — rectified module matrix, only
                   available when OpenCV itself manages to decode
    """
    payload, points, straight = _detector.detectAndDecode(image_bgr)
    module_grid = straight if straight is not None and straight.size > 0 else None

    if payload:
        return {"payload": payload, "decode_method": "opencv", "module_grid": module_grid}

    results = zbar_decode(image_bgr)
    if results:
        payload = results[0].data.decode("utf-8", errors="ignore")
        return {"payload": payload, "decode_method": "pyzbar", "module_grid": module_grid}

    return {"payload": None, "decode_method": None, "module_grid": module_grid}