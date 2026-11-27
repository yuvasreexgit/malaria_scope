"""
Step 6 — Red blood cell segmentation (classical image processing).

  1. Foreground: Otsu's threshold (Otsu 1979) on a "stain" channel.
     In bright-field Giemsa images, cells absorb green light, so
     255 - green is high inside cells and low in the bright background.
  2. Clean-up: fill holes (RBC central pallor), morphological opening,
     remove tiny specks.
  3. Split touching cells: distance transform + marker-based watershed.
  4. Size filter in physical units: area limits come from the estimated
     RBC size (pixel calibration, see estimate_scale).

Output: one integer label per cell plus bounding boxes.
"""
from dataclasses import dataclass

import cv2
import numpy as np
from scipy import ndimage as ndi
from skimage.feature import peak_local_max
from skimage.segmentation import watershed

NORMAL_RBC_DIAMETER_UM = 7.5   # typical normocyte diameter used as a surrogate scale


@dataclass
class Segmentation:
    labels: np.ndarray            # int32 label image (0 = background)
    boxes: list                   # (x, y, w, h) per cell, index i -> label i+1
    areas: np.ndarray
    rbc_diameter_px: float
    um_per_px: float
    foreground: np.ndarray        # binary mask before splitting (for display)
    distance: np.ndarray          # distance transform (for display)


def foreground_mask(img_rgb_enh: np.ndarray) -> np.ndarray:
    stain = 255 - img_rgb_enh[..., 1]
    stain = cv2.GaussianBlur(stain, (5, 5), 0)
    _, fg = cv2.threshold(stain, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    fg = fg > 0
    fg = ndi.binary_fill_holes(fg)
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    return fg


def estimate_rbc_diameter(fg: np.ndarray) -> float:
    """Median equivalent diameter of isolated, roughly round blobs (single cells)."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8))
    areas_all = stats[1:, cv2.CC_STAT_AREA]
    # Ignore small round specks (debris, platelets): only blobs at least 15% of the size of the
    # larger blobs count. Without this, debris was taken as the "typical cell" in some fields.
    min_area = max(50, 0.15 * np.percentile(areas_all, 90)) if len(areas_all) else 50
    diams = []
    for i in range(1, n):
        a = stats[i, cv2.CC_STAT_AREA]
        if a < min_area:
            continue
        m = (lab == i).astype(np.uint8)
        cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hull = cv2.contourArea(cv2.convexHull(cnts[0]))
        per = cv2.arcLength(cnts[0], True)
        circ = 4 * np.pi * a / max(per * per, 1)
        if hull > 0 and a / hull > 0.93 and circ > 0.75:   # single, convex, round
            diams.append(2 * np.sqrt(a / np.pi))
    if len(diams) < 5:                                    # fall back: all blobs
        areas = areas_all[areas_all >= min_area]
        return float(2 * np.sqrt(np.median(areas) / np.pi)) if len(areas) else 40.0
    return float(np.median(diams))


def segment_cells(img_rgb_enh: np.ndarray, um_per_px: float | None = None) -> Segmentation:
    fg = foreground_mask(img_rgb_enh)
    if um_per_px is None:
        d_px = estimate_rbc_diameter(fg)
        um_per_px = NORMAL_RBC_DIAMETER_UM / d_px        # surrogate pixel calibration
    else:
        d_px = NORMAL_RBC_DIAMETER_UM / um_per_px        # user-supplied (stage micrometer)

    dist = ndi.distance_transform_edt(fg)
    # One marker per cell: local maxima at least ~0.6 cell radius apart.
    min_dist = max(3, int(0.6 * d_px / 2))
    peaks = peak_local_max(dist, min_distance=min_dist, threshold_abs=0.25 * d_px / 2,
                           labels=ndi.label(fg)[0], exclude_border=False)
    markers = np.zeros(fg.shape, np.int32)
    for k, (r, c) in enumerate(peaks, start=1):
        markers[r, c] = k
    labels = watershed(-dist, markers, mask=fg)

    # Size filter in physical terms: keep 0.3x .. 3x the area of a typical RBC.
    ref_area = np.pi * (d_px / 2) ** 2
    out = np.zeros_like(labels)
    boxes, areas = [], []
    for lab_id in range(1, labels.max() + 1):
        m = labels == lab_id
        a = int(m.sum())
        if a < 0.3 * ref_area or a > 3.0 * ref_area:
            continue
        ys, xs = np.nonzero(m)
        x0, y0 = xs.min(), ys.min()
        w, h = xs.max() - x0 + 1, ys.max() - y0 + 1
        # drop cells cut by the image border (incomplete cells)
        H, W = m.shape
        if x0 == 0 or y0 == 0 or x0 + w >= W or y0 + h >= H:
            continue
        out[m] = len(boxes) + 1
        boxes.append((int(x0), int(y0), int(w), int(h)))
        areas.append(a)
    return Segmentation(out, boxes, np.array(areas), d_px, um_per_px, fg, dist)
