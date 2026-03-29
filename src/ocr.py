"""
ocr.py — EasyOCR wrapper for extracting text from TikTok post images.
The Reader is expensive to load (~5s), so it is cached with @st.cache_resource.
"""

from __future__ import annotations
import io
import re
from typing import Optional

from PIL import Image


MAX_DIMENSION = 1200  # resize images to this max dimension before OCR


def _resize_image(img: Image.Image, max_dim: int = MAX_DIMENSION) -> Image.Image:
    """Resize image so its longest side is at most max_dim, preserving aspect ratio."""
    w, h = img.size
    if max(w, h) <= max_dim:
        return img
    scale = max_dim / max(w, h)
    new_w, new_h = int(w * scale), int(h * scale)
    return img.resize((new_w, new_h), Image.LANCZOS)


def _clean_ocr_text(detections: list) -> str:
    """
    Convert EasyOCR detections to a clean string.
    detections: list of (bbox, text, confidence)
    Sorts top-to-bottom by the top-left y-coordinate of the bounding box.
    Filters detections below confidence threshold.
    """
    MIN_CONFIDENCE = 0.4
    MIN_LENGTH = 2

    # Each bbox is [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
    filtered = [
        (bbox, text, conf)
        for bbox, text, conf in detections
        if conf >= MIN_CONFIDENCE and len(text.strip()) >= MIN_LENGTH
    ]

    # Sort by the y-coordinate of the top of the bounding box
    filtered.sort(key=lambda x: x[0][0][1])

    fragments = []
    prev_y = None
    for bbox, text, _ in filtered:
        top_y = bbox[0][1]
        # Large y-gap → new line
        if prev_y is not None and (top_y - prev_y) > 30:
            fragments.append("\n")
        fragments.append(text.strip())
        prev_y = top_y

    raw = " ".join(fragments)
    # Collapse multiple spaces
    raw = re.sub(r"  +", " ", raw).strip()
    return raw


def extract_text_from_bytes(image_bytes: bytes, reader=None) -> tuple[str, str]:
    """
    Extract text from image bytes using EasyOCR.

    Returns:
        (text, error_message) — error_message is empty string on success.
    """
    if reader is None:
        return "", "OCR reader not initialized. Call get_ocr_reader() first."

    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img = _resize_image(img)

        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        detections = reader.readtext(img_bytes.read())
        text = _clean_ocr_text(detections)
        return text, ""

    except Exception as e:
        return "", f"OCR failed: {e}"


def get_ocr_reader():
    """
    Initialize and return an EasyOCR Reader.
    Call this inside a @st.cache_resource function to avoid reloading.
    """
    try:
        import easyocr
        return easyocr.Reader(["en"], gpu=False, verbose=False)
    except ImportError:
        return None
    except Exception as e:
        return None
