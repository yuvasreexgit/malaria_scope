"""
EXTERNAL evaluation of the whole-field pipeline on BBBC041 (P. vivax, different
site, camera and species from the NIH training data).

For each image of the BBBC041 *test* split (expert boxes = reference standard):
  1. Run the full pipeline (QC -> preprocessing -> segmentation -> classifier).
  2. Match each detected cell to a reference box (IoU >= 0.4, greedy, one-to-one).
  3. Segmentation metrics: recall/precision of finding reference RBCs
     (all red-cell classes; leukocytes and "difficult" excluded).
  4. Classification metrics on matched cells: reference infected
     (ring, trophozoite, schizont, gametocyte) vs uninfected red cell.
  5. Image-level triage: does an image with >=1 infected cell get >=1 flag?

Usage:  python scripts/eval_bbbc041.py [--limit N]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from malariascope.core.model import CellClassifier  # noqa: E402
from malariascope.core.pipeline import run_pipeline  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BBBC = ROOT / "data" / "raw" / "bbbc041" / "malaria"
INFECTED = {"ring", "trophozoite", "schizont", "gametocyte"}
RBC_CLASSES = INFECTED | {"red blood cell"}


def iou(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    iw = max(0, min(ax1, bx1) - max(ax0, bx0))
    ih = max(0, min(ay1, by1) - max(ay0, by0))
    inter = iw * ih
    return inter / max((ax1 - ax0) * (ay1 - ay0) + (bx1 - bx0) * (by1 - by0) - inter, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--split", default="test.json")
    args = ap.parse_args()

    clf = CellClassifier(ROOT / "models" / "mobilenetv2_malaria.pt")
    data = json.loads((BBBC / args.split).read_text())
    if args.limit:
        data = data[: args.limit]

    cell_rows, img_rows = [], []
    for k, rec in enumerate(data):
        path = BBBC / rec["image"]["pathname"].lstrip("/")
        bgr = cv2.imread(str(path))
        if bgr is None:
            print("missing", path)
            continue
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        t0 = time.perf_counter()
        res = run_pipeline(rgb, clf)
        secs = time.perf_counter() - t0
        s = res.image.shape[1] / rgb.shape[1]          # pipeline may downscale

        refs = []
        for o in rec["objects"]:
            if o["category"] not in RBC_CLASSES:
                continue
            bb = o["bounding_box"]
            refs.append(((bb["minimum"]["c"] * s, bb["minimum"]["r"] * s,
                          bb["maximum"]["c"] * s, bb["maximum"]["r"] * s),
                         o["category"] in INFECTED, o["category"]))
        dets = [((x, y, x + w, y + h), c) for c in res.cells for (x, y, w, h) in [c.box]]

        # greedy one-to-one matching by IoU
        pairs = sorted(((iou(d[0], r[0]), di, ri) for di, d in enumerate(dets)
                        for ri, r in enumerate(refs)), reverse=True)
        used_d, used_r = set(), set()
        for v, di, ri in pairs:
            if v < 0.4:
                break
            if di in used_d or ri in used_r:
                continue
            used_d.add(di); used_r.add(ri)
            c = dets[di][1]
            cell_rows.append({"image": k, "ref_infected": refs[ri][1], "ref_class": refs[ri][2],
                              "prob": c.prob, "flagged": c.flagged, "candidate": c.candidate, "iou": v})
        img_rows.append({"image": k, "n_ref_rbc": len(refs), "n_detected": len(dets),
                         "n_matched": len(used_r),
                         "ref_infected_cells": sum(r[1] for r in refs),
                         "matched_infected": sum(refs[ri][1] for ri in used_r),
                         "n_flagged": res.n_flagged, "qc": res.qc["overall"],
                         "seconds": secs, "rbc_diam_px": res.rbc_diameter_px})
        if k % 10 == 0:
            print(f"{k+1}/{len(data)}  refs {len(refs)}  dets {len(dets)}  matched {len(used_r)}  "
                  f"flagged {res.n_flagged}  {secs:.1f}s", flush=True)

    out = ROOT / "results"
    cells, imgs = pd.DataFrame(cell_rows), pd.DataFrame(img_rows)
    cells.to_csv(out / "bbbc041_cells.csv", index=False)
    imgs.to_csv(out / "bbbc041_images.csv", index=False)
    summarise(cells, imgs, clf)


def summarise(cells, imgs, clf):
    from sklearn.metrics import roc_auc_score, roc_curve
    from malariascope.core import metrics as M
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = ROOT / "results"
    y = cells["ref_infected"].to_numpy().astype(bool)
    p = cells["prob"].to_numpy()
    cand = cells["candidate"].to_numpy()
    base = json.loads((out / "baseline_summary.json").read_text())
    nih = json.loads((out / "nih_test_metrics.json").read_text())
    res = {"n_images": int(len(imgs)),
           "segmentation": {"ref_rbc": int(imgs["n_ref_rbc"].sum()), "detected": int(imgs["n_detected"].sum()),
                            "matched": int(imgs["n_matched"].sum()),
                            "recall": float(imgs["n_matched"].sum() / imgs["n_ref_rbc"].sum()),
                            "precision": float(imgs["n_matched"].sum() / max(imgs["n_detected"].sum(), 1)),
                            "infected_ref": int(imgs["ref_infected_cells"].sum()),
                            "infected_matched": int(imgs["matched_infected"].sum())},
           "cnn_auc": float(roc_auc_score(y, p)), "colour_rule_auc": float(roc_auc_score(y, cand)),
           "seconds_per_image_median": float(imgs["seconds"].median())}
    res["cnn_screening"] = M.summary(y, p >= clf.threshold)
    res["cnn_balanced"] = M.summary(y, p >= nih["threshold_val_youden"])
    res["colour_rule_balanced"] = M.summary(y, cand >= base["naive_colour_rule"]["threshold_youden"])
    res["per_stage_sensitivity_cnn"] = {
        c: {"n": int((cells["ref_class"] == c).sum()),
            "sensitivity": float(cells.loc[cells["ref_class"] == c, "flagged"].mean())}
        for c in sorted(INFECTED) if (cells["ref_class"] == c).any()}
    has_inf = imgs["ref_infected_cells"] > 0
    res["image_level"] = {"images_with_infection": int(has_inf.sum()),
                          "flagged_given_infection": float((imgs.loc[has_inf, "n_flagged"] > 0).mean()),
                          "images_without_infection": int((~has_inf).sum()),
                          "flagged_given_no_infection": float((imgs.loc[~has_inf, "n_flagged"] > 0).mean())
                          if (~has_inf).any() else None,
                          "median_flags_per_image": float(imgs["n_flagged"].median())}
    s, b = res["segmentation"], res["cnn_screening"]
    pc = lambda v: f"{100 * v:.1f}%"
    res["markdown"] = (
        f"Real results on {res['n_images']} BBBC041 test fields (different site, camera and species; never used for training).\n\n"
        f"- **Segmentation:** {s['matched']} of {s['ref_rbc']} expert-annotated red cells found (recall {pc(s['recall'])}); "
        f"{pc(s['precision'])} of detections matched an expert box. Cells cut by the image border are skipped by design.\n"
        f"- **CNN on matched cells** (screening threshold): sensitivity {pc(b['sensitivity'])}, specificity {pc(b['specificity'])}, "
        f"precision {pc(b['precision'])}; ROC-AUC {res['cnn_auc']:.3f} (internal NIH test: "
        f"{nih['methods']['CNN (MobileNetV2)']['auc']:.3f}).\n"
        f"- **Colour rule on the same cells:** ROC-AUC {res['colour_rule_auc']:.3f}.\n"
        f"- **Image level:** {pc(res['image_level']['flagged_given_infection'])} of fields containing parasites received at least one flag.\n"
        f"- Median processing time {res['seconds_per_image_median']:.1f} s per field on this laptop.")
    (out / "bbbc041_metrics.json").write_text(json.dumps(res, indent=2, default=float))

    fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
    for lab, sc, col in (("CNN", p, "#2a6f97"), ("Colour rule", cand, "#9b9b9b")):
        fpr, tpr, _ = roc_curve(y, sc)
        ax[0].plot(fpr, tpr, color=col, lw=2, label=f"{lab} (AUC {roc_auc_score(y, sc):.3f})")
    ax[0].plot([0, 1], [0, 1], ":", color="#bbb")
    ax[0].set(xlabel="False positive rate", ylabel="Sensitivity", title="External test (BBBC041, P. vivax)")
    ax[0].legend(frameon=False, fontsize=8, loc="lower right")
    labels = ["Internal\n(NIH test cells)", "External\n(segmented cells)", "External\nend-to-end"]
    n = nih["methods"]["CNN (MobileNetV2)"]
    e2e = b["TP"] / max(res["segmentation"]["infected_ref"], 1)   # flagged / ALL expert-infected cells
    res["end_to_end_sensitivity"] = e2e
    (out / "bbbc041_metrics.json").write_text(json.dumps(res, indent=2, default=float))
    ax[1].bar([0, 1, 2], [n["sensitivity"], b["sensitivity"], e2e], 0.35, color="#b23a48", label="Sensitivity")
    ax[1].bar([0.38, 1.38], [n["specificity"], b["specificity"]], 0.35, color="#2a6f97", label="Specificity")
    for x, v in zip([0, 1, 2, 0.38, 1.38], [n["sensitivity"], b["sensitivity"], e2e, n["specificity"], b["specificity"]]):
        ax[1].text(x, v + 0.015, f"{100 * v:.0f}%", ha="center", fontsize=8)
    ax[1].set_xticks([0.19, 1.19, 2], labels, fontsize=8); ax[1].set_ylim(0, 1.12)
    ax[1].set_title("Same model, same threshold")
    ax[1].legend(frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1.0, 0.02), facecolor="white")
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(out / "figures" / "fig_external.png", dpi=170)
    print(res["markdown"])


if __name__ == "__main__":
    main()
