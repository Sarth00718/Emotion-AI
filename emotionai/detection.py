"""Image validation and the OpenCV + FER pipeline with an MTCNN fallback."""
import hashlib
import io
import os
import threading

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from . import config

_lock = threading.Lock()  # the shared TFLite interpreter is not thread-safe
_fer = None
_mtcnn = None


class ImageError(Exception):
    """Message is safe to show to the user."""


def load_image(data: bytes) -> np.ndarray:
    """Validate raw bytes and return a BGR array (EXIF-rotated, downscaled)."""
    if not data:
        raise ImageError("The image is empty.")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ImageError("Image is larger than 5 MB.")
    try:
        image = Image.open(io.BytesIO(data))
        if image.format not in {"JPEG", "PNG"}:
            raise ImageError("Only JPEG and PNG images are supported.")
        if image.width * image.height > config.MAX_PIXELS:
            raise ImageError("Image dimensions are too large.")
        image = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ImageError("This file is not a readable image.")
    image.thumbnail((1600, 1600))
    return cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)


def image_digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fer_model():
    global _fer
    if _fer is None:
        from fer.fer import FER
        _fer = FER()
    return _fer


def is_ready() -> bool:
    """Return True once the FER model is loaded in memory."""
    return _fer is not None


def crop_face(bgr: np.ndarray, box: list, pad: int = 16) -> np.ndarray:
    """Return an RGB cropped thumbnail around [x, y, w, h]."""
    x, y, w, h = box
    x1 = max(0, x - pad)
    y1 = max(0, y - pad)
    x2 = min(bgr.shape[1], x + w + pad)
    y2 = min(bgr.shape[0], y + h + pad)
    return cv2.cvtColor(bgr[y1:y2, x1:x2], cv2.COLOR_BGR2RGB)


def warm_up():
    """Pre-load the FER model in a background thread so the first photo is fast."""
    def _load():
        with _lock:
            _fer_model()
    threading.Thread(target=_load, daemon=True).start()


def _mtcnn_boxes(bgr):
    global _mtcnn
    if _mtcnn is None:
        from mtcnn import MTCNN
        _mtcnn = MTCNN()
    found = _mtcnn.detect_faces(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    return [[int(v) for v in f["box"]] for f in found if f["confidence"] >= 0.90]


def format_faces(raw: list) -> list:
    faces = []
    for number, item in enumerate(sorted(raw, key=lambda r: int(r["box"][0])), start=1):
        scores = {e: round(float(item["emotions"].get(e, 0.0)), 4) for e in config.EMOTIONS}
        dominant = max(scores, key=scores.get)
        faces.append({
            "face_id": number, "box": [int(v) for v in item["box"]],
            "dominant": dominant, "confidence": scores[dominant], "scores": scores,
        })
    return faces


def _downscale_for_detection(bgr: np.ndarray, max_dim: int = 800):
    """Downscale large images for faster face detection and return (resized_bgr, scale)."""
    h, w = bgr.shape[:2]
    longest = max(h, w)
    if longest <= max_dim:
        return bgr, 1.0
    scale = max_dim / longest
    resized = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return resized, scale


def analyze(bgr: np.ndarray, use_mtcnn_fallback: bool = True):
    """Returns (faces, detector_name)."""
    small_bgr, scale = _downscale_for_detection(bgr)
    with _lock:
        model = _fer_model()
        raw = model.detect_emotions(small_bgr)
        detector = "opencv"
        if not raw and use_mtcnn_fallback:
            boxes = _mtcnn_boxes(small_bgr)
            if boxes:
                raw = model.detect_emotions(small_bgr, face_rectangles=boxes)
                detector = "mtcnn"
    if scale != 1.0:
        inv = 1.0 / scale
        for item in raw:
            item["box"] = [int(round(v * inv)) for v in item["box"]]
    return format_faces(raw), detector


def annotate(bgr: np.ndarray, faces: list) -> np.ndarray:
    """Return an RGB copy with numbered bounding boxes. Not persisted anywhere."""
    out = bgr.copy()
    scale = max(out.shape[1] / 1200, 0.5)
    for face in faces:
        x, y, w, h = face["box"]
        cv2.rectangle(out, (x, y), (x + w, y + h), (255, 212, 0), max(2, int(3 * scale)))
        label = f"#{face['face_id']} {face['dominant']} {face['confidence']:.0%}"
        cv2.putText(out, label, (x, max(y - 8, 18)), cv2.FONT_HERSHEY_SIMPLEX, 0.7 * scale,
                    (255, 212, 0), max(1, int(2 * scale)), cv2.LINE_AA)
    return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
