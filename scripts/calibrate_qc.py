"""
Look at the distribution of the image-QC measures on BBBC041 TRAINING images
(all usable, in-focus fields) and on deliberately blurred copies, to check
that the focus thresholds in malariascope/core/quality.py separate sharp from
blurred fields. Test images are not used.

Output: results/qc_calibration.json
Usage:  python scripts/calibrate_qc.py
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from malariascope.core.quality import assess_quality, FOCUS_FAIL, FOCUS_WARN  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "data" / "raw" / "bbbc041" / "malaria"


def main():
    data = json.loads((B / "training.json").read_text())
    rng = np.random.default_rng(0)
    pick = rng.choice(len(data), 60, replace=False)
    rows = {"sigma": [], "focus": [], "clipped": [], "bg": [], "cast": []}
    for k in pick:
        rgb = cv2.cvtColor(cv2.imread(str(B / data[k]["image"]["pathname"].lstrip("/"))), cv2.COLOR_BGR2RGB)
        for sigma in (0, 2, 4, 8):
            img = rgb if sigma == 0 else cv2.GaussianBlur(rgb, (0, 0), sigma)
            q = assess_quality(img)
            v = [i["value"] for i in q["items"]]
            for key, val in zip(("focus", "clipped", "bg", "cast"), v):
                rows[key].append(val)
            rows["sigma"].append(sigma)
    s = np.array(rows["sigma"]); f = np.array(rows["focus"])
    out = {"focus_thresholds": {"warn": FOCUS_WARN, "fail": FOCUS_FAIL}, "by_blur_sigma": {}}
    for sigma in (0, 2, 4, 8):
        m = s == sigma
        out["by_blur_sigma"][str(sigma)] = {
            "focus_p5": float(np.percentile(f[m], 5)), "focus_median": float(np.median(f[m])),
            "focus_p95": float(np.percentile(f[m], 95)),
            "share_pass": float((f[m] >= FOCUS_WARN).mean()), "share_fail": float((f[m] < FOCUS_FAIL).mean())}
    m0 = s == 0
    out["original"] = {k: [float(np.percentile(np.array(rows[k])[m0], p)) for p in (5, 50, 95)]
                       for k in ("clipped", "bg", "cast")}
    (ROOT / "results" / "qc_calibration.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
