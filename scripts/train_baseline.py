"""
Baseline classifier: hand-crafted colour/texture features + logistic regression.

Purpose: show, with real numbers, how far "classical" colour-based rules get,
so the report can justify why a learned CNN is used. Also reports the
pure colour-threshold rule ("any dark-purple pixels inside the cell?") that
many naive prototypes use.

Same patient-level split as the CNN; threshold chosen on validation only.

Usage:  python scripts/train_baseline.py
"""
import json
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from malariascope.core.candidates import chromatin_mask  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
from malariascope.core.metrics import youden_threshold  # noqa: E402


def features(img_rgb: np.ndarray) -> np.ndarray:
    fg = img_rgb.sum(axis=2) > 0
    if fg.sum() < 20:
        return np.zeros(27, dtype=np.float32)
    hsv = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2HSV)
    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
    feats = []
    for arr in (img_rgb, hsv, lab):                       # mean + std per channel (18)
        v = arr[fg].astype(np.float32)
        feats += list(v.mean(0)) + list(v.std(0))
    g = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gv = g[fg]
    feats += [np.percentile(gv, 5), np.percentile(gv, 50), gv.min()]          # dark spots (3)
    lap = cv2.Laplacian(g, cv2.CV_32F)
    feats += [np.abs(lap[fg]).mean()]                                           # texture (1)
    cm = chromatin_mask(img_rgb) & fg
    n, _, stats, _ = cv2.connectedComponentsWithStats(cm.astype(np.uint8))
    areas = stats[1:, cv2.CC_STAT_AREA] if n > 1 else np.array([0])
    feats += [cm.sum() / fg.sum(), n - 1, areas.max(), fg.sum(), 0.0]           # chromatin (5)
    return np.array(feats, dtype=np.float32)


def main():
    d = np.load(ROOT / "data" / "cache" / "nih_96.npz")
    X, y, split = d["X"], d["y"], d["split"]
    F = np.stack([features(im) for im in X])
    tr, va, te = split == 0, split == 1, split == 2

    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0))
    clf.fit(F[tr], y[tr])
    p = clf.predict_proba(F)[:, 1]

    # Naive colour-threshold rule: score = fraction of chromatin-coloured pixels
    # (dark + magenta relative to the cell; parameters tuned on validation patients).
    naive = F[:, 22]
    out = {}
    for name, s in (("logreg_features", p), ("naive_colour_rule", naive)):
        pos = np.sort(s[va & (y == 1)])
        thr = float(pos[int(np.floor(0.05 * len(pos)))])   # >=95% val sensitivity
        out[name] = {"val_auc": float(roc_auc_score(y[va], s[va])), "threshold": thr,
                     "threshold_youden": youden_threshold(y[va], s[va])}
    np.savez(ROOT / "results" / "baseline_scores.npz", logreg=p, naive=naive, y=y, split=split)
    with open(ROOT / "models" / "baseline_logreg.pkl", "wb") as f:
        pickle.dump(clf, f)
    (ROOT / "results" / "baseline_summary.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
