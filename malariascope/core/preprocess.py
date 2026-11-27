"""
Steps 3-5 — Preprocessing, noise reduction, contrast enhancement.

  white_balance  : make the background plasma neutral grey/white
                   (digital equivalent of setting white balance on a blank field)
  denoise        : light bilateral filter — smooths sensor noise but keeps edges,
                   so tiny chromatin dots are not erased
  enhance        : CLAHE on the L (lightness) channel of CIELAB — boosts local
                   contrast without shifting stain colours (Zuiderveld 1994)

The classifier receives white-balanced + denoised crops (NOT CLAHE), because
its training images (NIH) were not contrast-enhanced. CLAHE is used for
segmentation and for display only.
"""
import cv2
import numpy as np


def white_balance(img_rgb: np.ndarray) -> np.ndarray:
    """Scale each channel so the brightest 20% of pixels (background) become neutral."""
    f = img_rgb.astype(np.float32)
    grey = f.mean(axis=2)
    bg = grey >= np.percentile(grey, 80)
    ref = f[bg].mean(axis=0)                    # mean background colour per channel
    target = ref.mean()
    gains = target / np.maximum(ref, 1.0)
    return np.clip(f * gains, 0, 255).astype(np.uint8)


def denoise(img_rgb: np.ndarray) -> np.ndarray:
    return cv2.bilateralFilter(img_rgb, d=5, sigmaColor=30, sigmaSpace=5)


def enhance(img_rgb: np.ndarray, clip: float = 2.0, tiles: int = 8) -> np.ndarray:
    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(tiles, tiles))
    lab[..., 0] = clahe.apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)


def limit_size(img_rgb: np.ndarray, max_side: int = 1600) -> tuple[np.ndarray, float]:
    """Downscale very large uploads for speed. Returns (image, scale factor)."""
    h, w = img_rgb.shape[:2]
    s = min(1.0, max_side / max(h, w))
    if s < 1.0:
        img_rgb = cv2.resize(img_rgb, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
    return img_rgb, s
