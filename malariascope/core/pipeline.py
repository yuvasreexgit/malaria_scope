"""
Full whole-field pipeline used by the website and by the external evaluation:

  acquisition -> quality check -> preprocessing (white balance, denoise, CLAHE)
  -> RBC segmentation -> candidate detection -> CNN classification
  -> output (overlay, counts, triage message) -> human verification

The pipeline NEVER outputs "malaria positive/negative". It outputs a list of
cells with a model probability, which cells are FLAGGED for human review,
and an image-level triage suggestion.
"""
import time
from dataclasses import dataclass, field

import cv2
import numpy as np

from .candidates import candidate_score
from .cells import crop_cell, to_square
from .preprocess import denoise, enhance, limit_size, white_balance
from .quality import assess_quality
from .segment import segment_cells


@dataclass
class CellResult:
    idx: int
    box: tuple          # (x, y, w, h) in the analysed image
    area_px: int
    candidate: float    # fraction of chromatin-like pixels (prioritisation only)
    prob: float | None  # calibrated model probability of "parasitized" (None if no model)
    flagged: bool


@dataclass
class PipelineResult:
    image: np.ndarray                 # analysed (possibly downscaled) original
    steps: dict                       # name -> image for "inspect processed outputs"
    qc: dict
    cells: list = field(default_factory=list)
    rbc_diameter_px: float = 0.0
    um_per_px: float = 0.0
    threshold: float | None = None
    timings: dict = field(default_factory=dict)
    crops: np.ndarray | None = None   # model-input crops (N,96,96,3)

    @property
    def n_cells(self):
        return len(self.cells)

    @property
    def n_flagged(self):
        return sum(c.flagged for c in self.cells)

    def triage(self) -> str:
        if self.qc["overall"] == "fail":
            return "Image failed quality control - re-capture before any interpretation."
        if self.n_cells == 0:
            return "No red blood cells could be segmented - check image type and quality."
        if self.n_flagged > 0:
            return (f"PRIORITY REVIEW: {self.n_flagged} cell(s) flagged as suspicious. "
                    "A trained microscopist must confirm or reject each flagged cell.")
        return ("No cells flagged in this field. This is NOT a negative result: "
                "examine further fields and complete routine microscopic review.")


def run_pipeline(img_rgb: np.ndarray, classifier=None, um_per_px: float | None = None,
                 threshold: float | None = None) -> PipelineResult:
    t = {}
    t0 = time.perf_counter()
    img, scale = limit_size(img_rgb)
    if um_per_px is not None:
        um_per_px = um_per_px / scale
    qc = assess_quality(img)
    t["quality"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    wb = white_balance(img)
    dn = denoise(wb)
    en = enhance(dn)
    t["preprocess"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    seg = segment_cells(en, um_per_px)
    t["segmentation"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    raw_crops, cand = [], []
    for i, box in enumerate(seg.boxes):
        mask = seg.labels == (i + 1)
        c = crop_cell(dn, mask, box)
        raw_crops.append(c)
        cand.append(candidate_score(c))
    t["candidates"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    probs = [None] * len(raw_crops)
    crops = None
    if classifier is not None and raw_crops:
        crops = np.stack([to_square(c, classifier.size) for c in raw_crops])
        probs = list(classifier.predict_proba(crops))
        if threshold is None:
            threshold = classifier.threshold
    t["classification"] = time.perf_counter() - t0

    cells = []
    for i, box in enumerate(seg.boxes):
        p = None if probs[i] is None else float(probs[i])
        flagged = (p is not None) and (p >= threshold)
        cells.append(CellResult(i, box, int(seg.areas[i]), float(cand[i]), p, flagged))

    # Images for the "inspect each step" view.
    fg_vis = (seg.foreground * 255).astype(np.uint8)
    dist_vis = cv2.normalize(seg.distance, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    dist_vis = cv2.applyColorMap(dist_vis, cv2.COLORMAP_VIRIDIS)[..., ::-1]
    rng = np.random.default_rng(0)
    colours = rng.integers(60, 255, size=(seg.labels.max() + 1, 3), dtype=np.uint8)
    colours[0] = 0
    lab_vis = colours[seg.labels]
    steps = {"1 Original": img, "2 White-balanced": wb, "3 Denoised": dn,
             "4 Contrast enhanced (CLAHE)": en, "5 Foreground (Otsu)": fg_vis,
             "6 Distance transform": dist_vis, "7 Watershed cell labels": lab_vis}
    return PipelineResult(img, steps, qc, cells, seg.rbc_diameter_px, seg.um_per_px,
                          threshold, t, crops)


def draw_overlay(res: PipelineResult, show_all: bool = True) -> np.ndarray:
    """Boxes: grey = not flagged, orange->red = flagged (by probability)."""
    out = res.image.copy()
    lw = max(1, round(res.rbc_diameter_px / 25))
    for c in res.cells:
        x, y, w, h = c.box
        if c.flagged:
            colour = (230, 60, 30) if (c.prob or 0) >= 0.9 else (245, 150, 20)
            cv2.rectangle(out, (x, y), (x + w, y + h), colour, lw + 1)
            cv2.putText(out, f"{c.prob:.2f}", (x, max(10, y - 4)), cv2.FONT_HERSHEY_SIMPLEX,
                        max(0.35, res.rbc_diameter_px / 110), colour, lw, cv2.LINE_AA)
        elif show_all:
            cv2.rectangle(out, (x, y), (x + w, y + h), (150, 160, 170), lw)
    return out
