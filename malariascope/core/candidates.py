"""
Candidate detection: find stain-dense, purple "chromatin-like" pixels.

IMPORTANT: this is a *prioritisation* step only. Platelets, stain precipitate,
white-cell nuclei and Howell-Jolly bodies are also dark purple in Giemsa, so a
colour rule can NOT decide whether a cell is infected. The decision is made by
the trained classifier, and confirmed by a human.
"""
import cv2
import numpy as np


# k_L and k_a were chosen on the VALIDATION patients (grid search; best ROC-AUC 0.954).
K_L, K_A = 1.0, 1.5


def chromatin_mask(img_rgb: np.ndarray) -> np.ndarray:
    """Dark, magenta-purple pixels relative to the cell's own colour.

    Giemsa-stained chromatin is darker than the surrounding cell and shifted
    towards magenta (higher a* in CIELAB). Thresholds are set from the cell's
    own pixels, so the rule adapts to lighter or darker stain batches.
    """
    fg = img_rgb.sum(axis=2) > 0
    if fg.sum() < 10:
        return np.zeros(img_rgb.shape[:2], bool)
    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L, a = lab[..., 0], lab[..., 1]
    Lf, af = L[fg], a[fg]
    dark = L < (np.median(Lf) - K_L * max(Lf.std(), 3.0))
    magenta = a > (np.median(af) + K_A * max(af.std(), 1.5))
    return dark & magenta & fg


def candidate_score(img_rgb: np.ndarray) -> float:
    """Fraction of the cell's pixels that look chromatin-like (0..1)."""
    fg = img_rgb.sum(axis=2) > 0
    return float(chromatin_mask(img_rgb).sum() / max(fg.sum(), 1))
