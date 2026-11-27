"""
Robustness of the CNN to image-quality problems (NIH test patients).

Each test cell is degraded in a controlled way, then re-scored with the
threshold FIXED from validation. This measures how acquisition and staining
problems (the analytical variables discussed in the report) change sensitivity
and specificity.

Perturbations (applied to the 96x96 model input; background stays black):
  blur      Gaussian blur sigma (pixels)            -> poor focus
  jpeg      JPEG quality                            -> compression in storage
  exposure  brightness gain                         -> lamp / exposure error
  stain     shift toward blue or red in CIELAB b*   -> stain pH / batch / white balance
  noise     Gaussian noise SD (grey levels)         -> sensor noise, low light

Output: results/robustness.json, results/figures/fig_robustness.png
"""
import json
import sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from malariascope.core.model import CellClassifier  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def keep_bg(src, out):
    out = out.copy()
    out[src.sum(axis=2) == 0] = 0
    return out


def blur(X, s):
    return X if s == 0 else np.stack([keep_bg(x, cv2.GaussianBlur(x, (0, 0), s)) for x in X])


def jpeg(X, q):
    if q == 100:
        return X
    out = []
    for x in X:
        ok, buf = cv2.imencode(".jpg", x[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])
        out.append(keep_bg(x, cv2.imdecode(buf, cv2.IMREAD_COLOR)[..., ::-1]))
    return np.stack(out)


def exposure(X, g):
    return np.stack([keep_bg(x, np.clip(x.astype(np.float32) * g, 0, 255).astype(np.uint8)) for x in X])


def stain(X, db):
    out = []
    for x in X:
        lab = cv2.cvtColor(x, cv2.COLOR_RGB2LAB).astype(np.float32)
        lab[..., 2] = np.clip(lab[..., 2] + db, 0, 255)
        out.append(keep_bg(x, cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2RGB)))
    return np.stack(out)


def noise(X, sd, rng=np.random.default_rng(0)):
    return X if sd == 0 else np.stack([keep_bg(x, np.clip(x + rng.normal(0, sd, x.shape), 0, 255).astype(np.uint8)) for x in X])


TESTS = {"Blur (Gaussian sigma, px)": (blur, [0, 0.5, 1, 1.5, 2, 3]),
         "JPEG quality": (jpeg, [100, 75, 50, 30, 15, 8]),
         "Exposure gain": (exposure, [0.6, 0.8, 1.0, 1.2, 1.4]),
         "Stain colour shift (b*)": (stain, [-20, -10, 0, 10, 20]),
         "Noise (SD, grey levels)": (noise, [0, 5, 10, 20, 30])}


def main():
    torch.set_num_threads(4)
    d = np.load(ROOT / "data" / "cache" / "nih_96.npz")
    te = d["split"] == 2
    X, y = d["X"][te], d["y"][te]
    clf = CellClassifier(ROOT / "models" / "mobilenetv2_malaria.pt")
    thr = clf.threshold
    out = {}
    for name, (fn, levels) in TESTS.items():
        out[name] = []
        for lv in levels:
            p = clf.predict_proba(fn(X, lv))
            pred = p >= thr
            out[name].append({"level": lv, "auc": float(roc_auc_score(y, p)),
                              "sensitivity": float(pred[y == 1].mean()),
                              "specificity": float((~pred)[y == 0].mean())})
            print(name, lv, out[name][-1], flush=True)
    (ROOT / "results" / "robustness.json").write_text(json.dumps(out, indent=2))

    fig, axs = plt.subplots(1, 5, figsize=(13, 3), sharey=True)
    for a, (name, rows) in zip(axs, out.items()):
        lv = [r["level"] for r in rows]
        a.plot(lv, [r["sensitivity"] for r in rows], "o-", color="#b23a48", label="Sensitivity")
        a.plot(lv, [r["specificity"] for r in rows], "s-", color="#2a6f97", label="Specificity")
        a.set_title(name, fontsize=9); a.set_ylim(0, 1.02); a.grid(alpha=0.3)
        a.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylabel("At fixed validation threshold")
    axs[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(ROOT / "results" / "figures" / "fig_robustness.png", dpi=170)


if __name__ == "__main__":
    main()
