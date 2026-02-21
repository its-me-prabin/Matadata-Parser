"""
OCR module: preprocess card text block → run Tesseract → return (text, confidence).

Auto-detects available language packs:
  - Uses nep+eng if Nepali pack is installed
  - Falls back to eng-only if nep is missing
"""
import logging
import numpy as np
import cv2
import pytesseract
from PIL import Image

logger = logging.getLogger(__name__)

# Detect available languages once at import time
def _get_config():
    try:
        langs = pytesseract.get_languages()
        if 'nep' in langs:
            lang_str = 'nep+eng'
        else:
            lang_str = 'eng'
            logger.warning(f"Nepali lang pack not found (available: {langs}). Using eng only.")
    except Exception as e:
        lang_str = 'eng'
        logger.warning(f"Could not check Tesseract langs: {e}. Using eng only.")
    config = f'--psm 6 --oem 3 -l {lang_str}'
    logger.info(f"Tesseract config: {config}")
    return config

TESSERACT_CONFIG = _get_config()


def preprocess_text_block(image_array):
    """
    Prepare card text block for OCR.
    RGB array → grayscale → denoise → adaptive threshold → upscale if small.
    """
    if image_array is None or image_array.size == 0:
        raise ValueError("Empty image array passed to preprocess")

    # Ensure 3-channel uint8
    if len(image_array.shape) == 2:
        gray = image_array.astype(np.uint8)
    elif image_array.shape[2] == 4:
        gray = cv2.cvtColor(image_array.astype(np.uint8), cv2.COLOR_RGBA2GRAY)
    else:
        gray = cv2.cvtColor(image_array.astype(np.uint8), cv2.COLOR_RGB2GRAY)

    # Denoise
    try:
        denoised = cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)
    except Exception:
        denoised = gray

    # Adaptive threshold
    thresh = cv2.adaptiveThreshold(
        denoised, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=15, C=8
    )

    # Upscale if too small
    h, w = thresh.shape
    if w < 600:
        scale = 600 / w
        thresh = cv2.resize(thresh, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    return thresh


def run_ocr(image_array):
    """
    Run Tesseract OCR. Returns (text, confidence_0_to_1).
    Never raises — returns ('', 0.0) on any failure.
    """
    if image_array is None or image_array.size == 0:
        return '', 0.0

    try:
        preprocessed = preprocess_text_block(image_array)
        pil_image = Image.fromarray(preprocessed)

        # Get confidence data
        data = pytesseract.image_to_data(
            pil_image, config=TESSERACT_CONFIG,
            output_type=pytesseract.Output.DICT,
        )
        text = pytesseract.image_to_string(pil_image, config=TESSERACT_CONFIG)

        confidences = [
            int(c) for c in data.get('conf', [])
            if str(c).strip() not in ('', '-1') and int(c) >= 0
        ]
        avg_conf = (sum(confidences) / len(confidences) / 100.0) if confidences else 0.0

        return text.strip(), avg_conf

    except Exception as e:
        logger.error(f"OCR failed: {type(e).__name__}: {e}")
        # Last-resort: try simplest possible call
        try:
            pil = Image.fromarray(image_array.astype(np.uint8))
            text = pytesseract.image_to_string(pil, config='--psm 6 -l eng')
            return text.strip(), 0.3
        except Exception as e2:
            logger.error(f"OCR fallback also failed: {e2}")
            return '', 0.0


def run_ocr_pil(pil_image):
    return run_ocr(np.array(pil_image))
