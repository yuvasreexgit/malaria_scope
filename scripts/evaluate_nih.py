"""
INTERNAL test evaluation on the held-out NIH test PATIENTS (never used for
training, model selection, temperature or threshold choice).

Produces (results/):
  nih_test_scores.csv     per-cell probability for CNN, baseline and naive rule
  nih_test_metrics.json   metrics + Wilson CIs + patient-bootstrap CIs, timing,
                          calibration (ECE before/after temperature scaling)
  fig_*.png               ROC, PR, reliability diagram, confusion matrices,
                          example correct / incorrect cells
  human_set/              the 200-cell blinded reading set (images + key)

Usage:  python scripts/evaluate_nih.py
"""
import json
import sys
import time
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score, roc_curve, precision_recall_curve, average_precision_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from malariascope.core.model import CellClassifier, to_tensor  # noqa: E402
from malariascope.core import metrics as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FIG = RES / "figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans", "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150})
C_CNN, C_BASE, C_NAIVE, C_HUMAN = "#2a6f97", "#c9852b", "#9b9b9b", "#8e3b8e"


def main():
    torch.set_num_threads(4)
    df = pd.read_csv(ROOT / "data" / "splits" / "nih_split.csv")
    d = np.load(ROOT / "data" / "cache" / "nih_96.npz")
    te = d["split"] == 2
    X, y = d["X"][te], d["y"][te].astype(int)
    groups = df["patient"].to_numpy()[te]
    paths = df["path"].to_numpy()[te]

    clf = CellClassifier(ROOT / "models" / "mobilenetv2_malaria.pt")
    # raw logits (for "before calibration") and timing on this laptop
    with torch.no_grad():
        clf.model.eval()
        t0 = time.perf_counter()
        z = np.concatenate([clf.model(to_tensor(X[i:i + 256])).squeeze(1).numpy()
                            for i in range(0, len(X), 256)])
        secs = time.perf_counter() - t0
    p_raw = 1 / (1 + np.exp(-z))
    p_cal = 1 / (1 + np.exp(-z / clf.temperature))
    thr = clf.threshold

    b = np.load(RES / "baseline_scores.npz")
    bsum = json.loads((RES / "baseline_summary.json").read_text())
    p_base, s_naive = b["logreg"][te], b["naive"][te]

    out = {"n_test_cells": int(len(y)), "n_test_patients": int(len(np.unique(groups))),
           "n_parasitized": int(y.sum()), "n_uninfected": int((1 - y).sum()),
           "threshold_val_95sens": thr, "temperature": clf.temperature, "model": clf.meta}
    # Balanced operating point for the CNN: Youden threshold on VALIDATION patients.
    va = d["split"] == 1
    with torch.no_grad():
        zva = np.concatenate([clf.model(to_tensor(d["X"][va][i:i + 256])).squeeze(1).numpy()
                              for i in range(0, int(va.sum()), 256)])
    thr_youden = M.youden_threshold(d["y"][va], 1 / (1 + np.exp(-zva / clf.temperature)))
    out["threshold_val_youden"] = thr_youden

    # Each method at two operating points, both fixed on validation patients:
    #   screening = highest threshold giving >=95% validation sensitivity
    #   balanced  = Youden index (max sensitivity + specificity - 1)
    methods = {"CNN (MobileNetV2)": (p_cal, thr),
               "CNN, balanced threshold": (p_cal, thr_youden),
               "Baseline (features + logistic regression)": (p_base, bsum["logreg_features"]["threshold"]),
               "Baseline, balanced threshold": (p_base, bsum["logreg_features"]["threshold_youden"]),
               "Naive colour rule": (s_naive, bsum["naive_colour_rule"]["threshold"]),
               "Naive colour rule, balanced threshold": (s_naive, bsum["naive_colour_rule"]["threshold_youden"])}
    out["methods"] = {}
    for name, (s, t) in methods.items():
        pred = s >= t
        r = M.summary(y, pred)
        r["auc"] = float(roc_auc_score(y, s))
        r["threshold"] = float(t)
        r["sensitivity_patient_boot_ci"] = M.patient_bootstrap(
            y, pred, groups, lambda a, b_: (a & b_).sum() / max(a.sum(), 1))
        r["specificity_patient_boot_ci"] = M.patient_bootstrap(
            y, pred, groups, lambda a, b_: (~a.astype(bool) & ~b_).sum() / max((1 - a).sum(), 1))
        out["methods"][name] = r

    e_raw, rows_raw = M.ece(p_raw, y)
    e_cal, rows_cal = M.ece(p_cal, y)
    out["calibration"] = {"ece_before": e_raw, "ece_after": e_cal,
                          "bins_before": rows_raw, "bins_after": rows_cal}
    out["timing"] = {"cnn_seconds_total": secs, "cnn_ms_per_cell": 1000 * secs / len(y),
                     "hardware": "Intel Core i-series 6th gen, 4 threads, CPU only"}
    cnn = out["methods"]["CNN (MobileNetV2)"]
    out["prevalence_example"] = {f"{p:.3f}": M.ppv_at_prevalence(cnn["sensitivity"], cnn["specificity"], p)
                                 for p in (0.5, 0.1, 0.02, 0.005)}

    pd.DataFrame({"path": paths, "patient": groups, "label": y, "p_cnn": p_cal, "p_cnn_raw": p_raw,
                  "p_baseline": p_base, "naive_score": s_naive}).to_csv(RES / "nih_test_scores.csv", index=False)
    (RES / "nih_test_metrics.json").write_text(json.dumps(out, indent=2))

    # ---------- figures ----------
    fig, ax = plt.subplots(1, 2, figsize=(9, 4))
    for name, s, c in (("CNN", p_cal, C_CNN), ("Baseline", p_base, C_BASE), ("Naive colour", s_naive, C_NAIVE)):
        fpr, tpr, _ = roc_curve(y, s)
        ax[0].plot(fpr, tpr, color=c, lw=2, label=f"{name} (AUC {roc_auc_score(y, s):.3f})")
        pr, rc, _ = precision_recall_curve(y, s)
        ax[1].plot(rc, pr, color=c, lw=2, label=f"{name} (AP {average_precision_score(y, s):.3f})")
    ax[0].plot([0, 1], [0, 1], ls=":", color="#bbb")
    ax[0].set(xlabel="False positive rate (1 - specificity)", ylabel="Sensitivity", title="ROC curve")
    ax[1].set(xlabel="Recall (sensitivity)", ylabel="Precision", title="Precision-recall curve")
    for a in ax:
        a.legend(frameon=False, loc="lower right" if a is ax[0] else "lower left", fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "fig_roc_pr.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.3, 4.2))
    ax.plot([0, 1], [0, 1], ls=":", color="#999", label="Perfect calibration")
    for rows, c, lab in ((rows_raw, C_NAIVE, f"Before (ECE {e_raw:.3f})"),
                         (rows_cal, C_CNN, f"After temperature scaling (ECE {e_cal:.3f})")):
        ax.plot([r[2] for r in rows], [r[3] for r in rows], "o-", color=c, label=lab)
    ax.set(xlabel="Mean predicted probability", ylabel="Observed fraction parasitized",
           title="Reliability diagram (test set)")
    ax.legend(frameon=False, fontsize=8); fig.tight_layout(); fig.savefig(FIG / "fig_reliability.png"); plt.close(fig)

    fig, axs = plt.subplots(1, 3, figsize=(10, 3.3))
    for a, name in zip(axs, ["CNN (MobileNetV2)", "Baseline (features + logistic regression)", "Naive colour rule"]):
        r = out["methods"][name]
        cm = np.array([[r["TP"], r["FN"]], [r["FP"], r["TN"]]])
        a.imshow(cm, cmap="Blues")
        for (i, j), v in np.ndenumerate(cm):
            a.text(j, i, f"{v}", ha="center", va="center", fontsize=12,
                   color="white" if v > cm.max() / 2 else "black")
        a.set_xticks([0, 1], ["Flagged", "Not flagged"]); a.set_yticks([0, 1], ["Parasitized", "Uninfected"])
        a.set_title(name.split(" (")[0], fontsize=10)
    fig.tight_layout(); fig.savefig(FIG / "fig_confusion.png"); plt.close(fig)

    # example cells: TP, FN, FP, TN (highest-confidence errors are most instructive)
    pred = p_cal >= thr
    cats = {"True positive": np.nonzero((y == 1) & pred)[0], "False negative (missed)": np.nonzero((y == 1) & ~pred)[0],
            "False positive (over-call)": np.nonzero((y == 0) & pred)[0], "True negative": np.nonzero((y == 0) & ~pred)[0]}
    fig, axs = plt.subplots(4, 6, figsize=(8, 6))
    rng = np.random.default_rng(1)
    for r_i, (name, idx) in enumerate(cats.items()):
        pick = rng.choice(idx, size=min(6, len(idx)), replace=False) if len(idx) else []
        for c_i in range(6):
            a = axs[r_i, c_i]; a.axis("off")
            if c_i < len(pick):
                i = pick[c_i]
                a.imshow(cv2.cvtColor(cv2.imread(str(ROOT / paths[i])), cv2.COLOR_BGR2RGB))
                a.set_title(f"p={p_cal[i]:.2f}", fontsize=7)
        axs[r_i, 0].text(-0.15, 0.5, name, transform=axs[r_i, 0].transAxes, ha="right", va="center", fontsize=8)
    fig.subplots_adjust(left=0.22, wspace=0.05, hspace=0.35)
    fig.savefig(FIG / "fig_examples.png"); plt.close(fig)

    # ---------- human reading set: 100 + 100 random test cells, stratified ----------
    hs = RES / "human_set"; (hs / "images").mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)
    pick = np.concatenate([rng.choice(np.nonzero(y == 1)[0], 100, replace=False),
                           rng.choice(np.nonzero(y == 0)[0], 100, replace=False)])
    pick = rng.permutation(pick)
    rows = []
    for k, i in enumerate(pick):
        fn = f"cell_{k+1:03d}.png"
        cv2.imwrite(str(hs / "images" / fn), cv2.imread(str(ROOT / paths[i])))
        rows.append({"item": k + 1, "file": fn, "label": int(y[i]), "patient": groups[i],
                     "p_cnn": float(p_cal[i]), "cnn_flag": bool(p_cal[i] >= thr), "source": paths[i]})
    pd.DataFrame(rows).to_csv(hs / "key.csv", index=False)

    print(json.dumps({k: {m: (round(v, 4) if isinstance(v, float) else v) for m, v in r.items()
                          if m in ("sensitivity", "specificity", "precision", "accuracy", "f1", "auc", "TP", "FP", "FN", "TN")}
                      for k, r in out["methods"].items()}, indent=1))
    print("ECE before/after:", round(e_raw, 4), round(e_cal, 4), "| ms/cell:", round(out["timing"]["cnn_ms_per_cell"], 2))


if __name__ == "__main__":
    main()
