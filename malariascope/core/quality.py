"""
Step 2 — Image quality assessment (image QC).

An algorithm should refuse to give confident output on an image that a
microscopist would also reject. Each check returns a value, a status
(pass / warn / fail) and a plain-language reason.

Thresholds are deliberately simple and are documented in the report. They
were set by looking at the distribution of these measures on the public
BBBC041 field images (see scripts/calibrate_qc.py), NOT tuned on test labels.
"""
from dataclasses import dataclass, asdict

import cv2
import numpy as np

# Thresholds (see calibrate_qc.py for how they were chosen)
# Variance of Laplacian on a 1024-px-wide, contrast-stretched grey image. On 60 BBBC041
# TRAINING fields: sharp originals median 121 (5th pct 58); Gaussian blur sigma=2 px median 19;
# sigma=4 px median 8. (scripts/calibrate_qc.py)
FOCUS_FAIL, FOCUS_WARN = 25.0, 45.0
CLIP_WARN, CLIP_FAIL = 0.02, 0.10            # fraction of saturated / black pixels
BG_BRIGHT_WARN = 150                          # background should be bright in bright-field
CAST_WARN = 18.0                              # background colour cast (a*, b* distance from neutral)


@dataclass
class QCItem:
    name: str
    value: float
    status: str      # "pass" | "warn" | "fail"
    message: str


def _std_width(img_rgb: np.ndarray, width: int = 1024) -> np.ndarray:
    h, w = img_rgb.shape[:2]
    if w == width:
        return img_rgb
    s = width / w
    return cv2.resize(img_rgb, (width, max(1, round(h * s))), interpolation=cv2.INTER_AREA)


def assess_quality(img_rgb: np.ndarray) -> dict:
    img = _std_width(img_rgb)
    grey = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    items = []

    # 1. Focus / sharpness: blurred images have little high-frequency energy.
    #    The grey image is first contrast-stretched (1st-99th percentile -> 0-255), because the
    #    raw Laplacian variance also scales with contrast: a sharp but low-contrast camera would
    #    otherwise be rejected (this happened with the BBBC041 test camera; see report).
    lo, hi = np.percentile(grey, (1, 99))
    stretched = np.clip((grey.astype(np.float32) - lo) * 255.0 / max(hi - lo, 1.0), 0, 255)
    focus = float(cv2.Laplacian(stretched, cv2.CV_64F).var())
    st = "fail" if focus < FOCUS_FAIL else "warn" if focus < FOCUS_WARN else "pass"
    items.append(QCItem("Focus (sharpness)", focus, st,
                        {"pass": "Image is sharp enough for cell-level analysis.",
                         "warn": "Image is somewhat soft; small ring forms may be missed.",
                         "fail": "Image is out of focus; re-focus with the fine knob and re-capture."}[st]))

    # 2. Exposure: clipping INSIDE cells destroys stain-colour information.
    #    (A saturated white background is common in bright-field and harmless,
    #     so only pixels belonging to cells - darker than Otsu's threshold - count.)
    _, cellmask = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    cells = cellmask > 0
    if cells.sum() > 0:
        clipped = float(((grey[cells] >= 250) | (grey[cells] <= 5)).mean())
    else:
        clipped = 1.0
    st = "fail" if clipped > CLIP_FAIL else "warn" if clipped > CLIP_WARN else "pass"
    items.append(QCItem("Exposure (clipped cell pixels)", clipped, st,
                        {"pass": "No clipping inside cells.",
                         "warn": "Some cell pixels are clipped; reduce exposure or lamp intensity.",
                         "fail": "Cells are heavily over/under-exposed; stain colour cannot be trusted."}[st]))

    # 3. Background brightness & colour cast (proxy for illumination / white balance / stain pH).
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0]
    bg = L >= np.percentile(L, 80)                    # brightest 20% ~ background plasma
    bg_L = float(L[bg].mean())
    a, b = lab[..., 1][bg].mean() - 128, lab[..., 2][bg].mean() - 128
    cast = float(np.hypot(a, b))
    st = "warn" if bg_L < BG_BRIGHT_WARN else "pass"
    items.append(QCItem("Illumination (background brightness)", bg_L, st,
                        "Background is bright, as expected for bright-field." if st == "pass"
                        else "Background is dark; check lamp intensity, condenser and aperture diaphragm."))
    st = "warn" if cast > CAST_WARN else "pass"
    items.append(QCItem("Colour cast of background", cast, st,
                        "Background is near-neutral." if st == "pass"
                        else "Strong colour cast; check camera white balance (and stain/buffer pH)."))

    order = {"pass": 0, "warn": 1, "fail": 2}
    overall = max((i.status for i in items), key=order.get)
    return {"overall": overall, "items": [asdict(i) for i in items]}
