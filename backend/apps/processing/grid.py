"""
Grid detection for Nepal voter registry PDF cards.

Layout facts confirmed from actual document:
- 5 columns per page
- ~5–6 rows per page (varies)
- Explicit printed border lines between cards
- Page header: ~8% from top (government logo + district info)
- Page footer: ~4% from bottom (summary line)
- Photo: LEFT side of each card (~28% of card width)
- Text block: RIGHT side (~72% of card width)
"""

import logging
import numpy as np
import cv2
from django.conf import settings

logger = logging.getLogger(__name__)

# ── Configurable constants (set via env vars → Django settings) ──
GRID_COLS       = getattr(settings, 'GRID_COLS', 5)
GRID_ROWS       = getattr(settings, 'GRID_ROWS', 6)
PAGE_TOP_SKIP   = getattr(settings, 'PAGE_TOP_SKIP', 0.08)
PAGE_BOT_SKIP   = getattr(settings, 'PAGE_BOTTOM_SKIP', 0.04)
PHOTO_RATIO     = getattr(settings, 'PHOTO_WIDTH_RATIO', 0.28)


def page_to_array(pil_image):
    """Convert PIL Image to numpy BGR array for OpenCV."""
    return np.array(pil_image)


def detect_card_regions(page_array):
    """
    Main entry: detect all card bounding boxes on a page.
    Returns list of (x, y, w, h) sorted row-major (top→bottom, left→right).

    Strategy:
    1. Crop out page header and footer
    2. Try morphological line detection (works when borders are clear)
    3. Fallback: divide content area into uniform GRID_COLS × GRID_ROWS grid
    """
    page_h, page_w = page_array.shape[:2]

    # ── Content area bounds ──────────────────────────────────
    y_start = int(page_h * PAGE_TOP_SKIP)
    y_end   = int(page_h * (1.0 - PAGE_BOT_SKIP))
    content = page_array[y_start:y_end, 0:page_w]
    content_h = y_end - y_start

    regions = _detect_with_lines(content, page_w, content_h)

    if len(regions) < (GRID_COLS * 2):  # sanity: expect at least 2 full rows
        logger.warning(
            f"Line detection found only {len(regions)} regions — falling back to uniform grid"
        )
        regions = _uniform_grid(page_w, content_h)

    # Translate y back to full-page coordinates
    regions = [(x, y + y_start, w, h) for (x, y, w, h) in regions]

    # Sort: top-to-bottom then left-to-right with tolerance
    row_height = content_h // GRID_ROWS
    regions.sort(key=lambda r: (r[1] // (row_height // 2), r[0]))

    logger.debug(f"Detected {len(regions)} card regions on page")
    return regions


def _detect_with_lines(content_array, page_w, content_h):
    """Detect grid using horizontal + vertical morphological line extraction."""
    gray = cv2.cvtColor(content_array, cv2.COLOR_RGB2GRAY)

    # Mild blur to reduce noise before thresholding
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    _, binary = cv2.threshold(blur, 180, 255, cv2.THRESH_BINARY_INV)

    # ── Horizontal lines ─────────────────────────────────────
    h_len   = max(page_w // 6, 80)
    h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (h_len, 1))
    h_lines  = cv2.morphologyEx(binary, cv2.MORPH_OPEN, h_kernel, iterations=2)

    # ── Vertical lines ────────────────────────────────────────
    v_len    = max(content_h // 8, 30)
    v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, v_len))
    v_lines  = cv2.morphologyEx(binary, cv2.MORPH_OPEN, v_kernel, iterations=2)

    # ── Combine and dilate ────────────────────────────────────
    grid_mask = cv2.add(h_lines, v_lines)
    dilate_k  = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    grid_mask = cv2.dilate(grid_mask, dilate_k, iterations=2)

    # ── Find cell contours inside grid ────────────────────────
    contours, hierarchy = cv2.findContours(
        grid_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE
    )

    min_card_area  = (page_w / GRID_COLS) * (content_h / GRID_ROWS) * 0.35
    max_card_area  = (page_w / GRID_COLS) * (content_h / GRID_ROWS) * 3.0
    min_aspect     = 0.6    # width / height
    max_aspect     = 5.0

    regions = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        area   = w * h
        aspect = w / h if h > 0 else 0

        if min_card_area < area < max_card_area and min_aspect < aspect < max_aspect:
            # Exclude contours that span almost the full page width (header/footer lines)
            if w < page_w * 0.85:
                regions.append((x, y, w, h))

    # Deduplicate overlapping regions
    regions = _deduplicate(regions)
    return regions


def _deduplicate(regions, iou_threshold=0.4):
    """Remove heavily overlapping bounding boxes (keep larger one)."""
    if not regions:
        return regions

    regions = sorted(regions, key=lambda r: r[2] * r[3], reverse=True)
    kept = []

    for r in regions:
        rx1, ry1, rw, rh = r
        rx2, ry2 = rx1 + rw, ry1 + rh
        overlaps = False

        for k in kept:
            kx1, ky1, kw, kh = k
            kx2, ky2 = kx1 + kw, ky1 + kh

            inter_x = max(0, min(rx2, kx2) - max(rx1, kx1))
            inter_y = max(0, min(ry2, ky2) - max(ry1, ky1))
            inter   = inter_x * inter_y
            union   = rw * rh + kw * kh - inter
            iou     = inter / union if union > 0 else 0

            if iou > iou_threshold:
                overlaps = True
                break

        if not overlaps:
            kept.append(r)

    return kept


def _uniform_grid(page_w, content_h):
    """Fallback: divide content area into equal GRID_COLS × GRID_ROWS cells."""
    cell_w = page_w // GRID_COLS
    cell_h = content_h // GRID_ROWS
    regions = []
    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            x = col * cell_w
            y = row * cell_h
            regions.append((x, y, cell_w, cell_h))
    return regions


def crop_text_block_OLD(card_array):
    """
    From a single card array, discard the photo (left ~PHOTO_RATIO)
    and return only the text block (right portion).
    """
    _, w = card_array.shape[:2]
    text_start = int(w * PHOTO_RATIO)
    return card_array[:, text_start:]


def deskew(image_array):
    """
    Correct small rotation in a card image.
    Uses minimum area rectangle of text pixels to estimate skew angle.
    Skips correction if angle is < 0.5° to avoid unnecessary resampling.
    """
    gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(thresh > 0))

    if len(coords) < 10:
        return image_array

    angle = cv2.minAreaRect(coords)[-1]

    # minAreaRect returns -90 to 0; normalise
    if angle < -45:
        angle = 90 + angle

    if abs(angle) < 0.5:
        return image_array  # not worth rotating

    h, w = image_array.shape[:2]
    centre = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(centre, angle, 1.0)
    rotated = cv2.warpAffine(
        image_array, M, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )
    return rotated


def crop_text_block(card_array):
    """
    Discard photo (RIGHT side ~PHOTO_RATIO) and return text block (LEFT side).
    Nepal voter registry: photo is on the RIGHT, text on the LEFT.
    """
    _, w = card_array.shape[:2]
    text_end = int(w * (1.0 - PHOTO_RATIO))
    return card_array[:, :text_end]
