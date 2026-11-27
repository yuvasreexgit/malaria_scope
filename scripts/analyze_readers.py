"""
Human reader study analysis: every completed reader vs the CNN on the SAME 200 blinded test cells.

"Unsure" is analysed two ways:
  conservative = counted as flagged for review (the safe screening choice)
  decided-only = unsure answers excluded (shows accuracy when the reader committed)
Outputs: results/human_metrics.json, results/figures/fig_human_vs_cnn.png
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from malariascope.core import metrics as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def main():
    key = pd.read_csv(RES / "human_set" / "key.csv").set_index("item")
    y = key["label"].to_numpy().astype(bool)
    cnn_pred = key["cnn_flag"].to_numpy().astype(bool)
    nih = json.loads((RES / "nih_test_metrics.json").read_text())
    out = {"n_cells": int(len(key)), "n_parasitized": int(y.sum()),
           "cnn": M.summary(y, cnn_pred), "readers": {}}
    out["cnn"]["ms_per_cell"] = nih["timing"]["cnn_ms_per_cell"]
    answers = {}
    for f in sorted((RES / "human_reads").glob("*.csv")):
        d = pd.read_csv(f).drop_duplicates("item", keep="last").set_index("item")
        if len(d) < len(key):
            continue
        d = d.loc[key.index]
        ans = d["answer"].to_numpy()
        answers[f.stem] = ans
        cons = (ans == "parasitized") | (ans == "unsure")
        decided = ans != "unsure"
        r = {"conservative": M.summary(y, cons),
             "decided_only": M.summary(y[decided], ans[decided] == "parasitized"),
             "n_unsure": int((ans == "unsure").sum()),
             "unsure_true_parasitized": int(((ans == "unsure") & y).sum()),
             "seconds_median": float(d["seconds"].median()),
             "seconds_iqr": [float(d["seconds"].quantile(.25)), float(d["seconds"].quantile(.75))],
             "seconds_total": float(d["seconds"].sum()),
             "mcnemar_vs_cnn": M.mcnemar(cnn_pred == y, cons == y),
             "agreement_with_cnn": float(((ans == "parasitized") == cnn_pred)[decided].mean())}
        # where do human and algorithm disagree?
        r["cnn_right_human_wrong"] = int(((cnn_pred == y) & (cons != y)).sum())
        r["human_right_cnn_wrong"] = int(((cnn_pred != y) & (cons == y)).sum())
        r["both_wrong"] = int(((cnn_pred != y) & (cons != y)).sum())
        out["readers"][f.stem] = r
    codes = list(answers)
    out["kappa"] = {f"{a}-{b}": M.cohen_kappa(answers[a], answers[b])
                    for i, a in enumerate(codes) for b in codes[i + 1:]}
    (RES / "human_metrics.json").write_text(json.dumps(out, indent=2, default=float))

    # figure: sensitivity / specificity bars + time
    labels = ["CNN"] + [f"Reader {c}" for c in codes]
    sens = [out["cnn"]["sensitivity"]] + [out["readers"][c]["conservative"]["sensitivity"] for c in codes]
    spec = [out["cnn"]["specificity"]] + [out["readers"][c]["conservative"]["specificity"] for c in codes]
    lo_s = [out["cnn"]["sensitivity_ci"]] + [out["readers"][c]["conservative"]["sensitivity_ci"] for c in codes]
    lo_p = [out["cnn"]["specificity_ci"]] + [out["readers"][c]["conservative"]["specificity_ci"] for c in codes]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), gridspec_kw={"width_ratios": [2, 1]})
    for off, vals, ci, col, lab in ((-0.18, sens, lo_s, "#b23a48", "Sensitivity"), (0.18, spec, lo_p, "#2a6f97", "Specificity")):
        err = np.array([[v - c[0], c[1] - v] for v, c in zip(vals, ci)]).T
        ax[0].bar(x + off, vals, 0.34, color=col, label=lab, yerr=err, capsize=3)
        for xi, v in zip(x + off, vals):
            ax[0].text(xi, v + 0.06, f"{100 * v:.0f}%", ha="center", fontsize=8)
    ax[0].set_xticks(x, labels); ax[0].set_ylim(0, 1.15)
    ax[0].set_title("Same 200 blinded test cells (Wilson 95% CI)", fontsize=10)
    ax[0].legend(frameon=False, fontsize=8, loc="lower right")
    t = [out["cnn"]["ms_per_cell"] / 1000] + [out["readers"][c]["seconds_median"] for c in codes]
    ax[1].bar(x, t, 0.5, color=["#2a6f97"] + ["#8e3b8e"] * len(codes))
    ax[1].set_yscale("log"); ax[1].set_xticks(x, labels)
    ax[1].set_title("Median time per cell (s, log scale)", fontsize=10)
    for xi, v in zip(x, t):
        ax[1].text(xi, v * 1.3, f"{v:.3g} s", ha="center", fontsize=8)
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(RES / "figures" / "fig_human_vs_cnn.png", dpi=170)
    print(json.dumps({"cnn": {k: out["cnn"][k] for k in ("sensitivity", "specificity", "TP", "FP", "FN", "TN")},
                      "readers": {c: {"cons": {k: r["conservative"][k] for k in ("sensitivity", "specificity", "precision", "accuracy", "TP", "FP", "FN", "TN")},
                                      "cons_ci": [r["conservative"]["sensitivity_ci"], r["conservative"]["specificity_ci"]],
                                      "decided": {k: r["decided_only"][k] for k in ("sensitivity", "specificity", "accuracy", "TP", "FP", "FN", "TN")},
                                      **{k: r[k] for k in ("n_unsure", "unsure_true_parasitized", "seconds_median", "seconds_iqr", "seconds_total",
                                                           "mcnemar_vs_cnn", "cnn_right_human_wrong", "human_right_cnn_wrong", "both_wrong")}}
                                  for c, r in out["readers"].items()},
                      "kappa": out["kappa"]}, indent=1, default=float))


if __name__ == "__main__":
    main()
