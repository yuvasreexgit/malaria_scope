"""
Helpers that turn a single red-blood-cell crop into the fixed-size square image
the classifier expects. Used by BOTH training (NIH crops) and the live app
(crops cut out of a whole microscope field), so the model always sees cells
prepared the same way.
"""
from pathlib import Path

import cv2
import numpy as np


def to_square(img_rgb: np.ndarray, size: int) -> np.ndarray:
    """Resize keeping aspect ratio, then pad with black to size x size.

    The NIH crops already have a black background outside the cell, so black
    padding matches how training images look.
    """
    h, w = img_rgb.shape[:2]
    s = size / max(h, w)
    nh, nw = max(1, round(h * s)), max(1, round(w * s))
    small = cv2.resize(img_rgb, (nw, nh), interpolation=cv2.INTER_AREA)
    out = np.zeros((size, size, 3), dtype=np.uint8)
    y0, x0 = (size - nh) // 2, (size - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = small
    return out


def load_cell_square(path: Path, size: int) -> np.ndarray:
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise IOError(f"cannot read {path}")
    return to_square(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), size)


def crop_cell(field_rgb: np.ndarray, cell_mask: np.ndarray, bbox, pad: int = 4) -> np.ndarray:
    """Cut one cell out of a whole field image and black out everything that is
    not that cell (mimics the NIH crop style)."""
    x, y, w, h = bbox
    H, W = field_rgb.shape[:2]
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(W, x + w + pad), min(H, y + h + pad)
    crop = field_rgb[y0:y1, x0:x1].copy()
    m = cell_mask[y0:y1, x0:x1]
    # Slightly dilate so parasite material on the membrane edge is not cut off.
    m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0
    crop[~m] = 0
    return crop
