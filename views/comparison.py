"""Human vs Algorithm: real results only. Anything illustrative is labelled as such."""
import numpy as np
import pandas as pd
import streamlit as st

from malariascope import ui
from malariascope.core import metrics as M

ui.setup_page()
ui.eyebrow("Evaluation")
st.title("Human vs algorithm")

a, b = st.columns(2)
with a:
    ui.card("How the microscopist examines the image",
            "Systematic field-by-field scan at ~1000×; recognises parasite stages by shape, chromatin dot, "
            "cytoplasm and pigment; uses context (cell size, stippling, neighbouring cells) and rejects "
            "artefacts. Judgement is flexible but varies with experience and fatigue.")
with b:
    ui.card("How the algorithm examines it",
            "Every cell is segmented and scored by the same fixed function. It never tires and always gives "
            "the same answer for the same image, but it only knows what was in its training data and may be "
            "confidently wrong on unfamiliar stains, cameras or species.")

st.subheader("Fair-comparison design")
st.markdown(
    "- **Reference standard:** independent expert annotation supplied with the NIH dataset (expert slide reader, "
    "Mahidol–Oxford Tropical Medicine Research Unit). Neither the readers nor the model define the truth.\n"
    "- **Patient-level split:** training, validation and test sets contain *different patients*.\n"
    "- **Same images:** human readers and the model read the identical 200-cell blinded test subset.\n"
    "- **Threshold chosen before testing:** on validation patients only, targeting ≥95% sensitivity.")

nih = ui.load_json("nih_test_metrics.json")
if nih is None:
    ui.note("Test-set results are not available yet (run <code>scripts/evaluate_nih.py</code>). "
            "No numbers are shown rather than invented ones.", "warn")
    ui.footer(); st.stop()


def pct(x):
    return f"{100 * x:.1f}%"


def ci(t):
    return f"{100 * t[0]:.1f}–{100 * t[1]:.1f}"


st.subheader("1 · Algorithm on the full held-out test set (NIH)")
st.caption(f"{nih['n_test_cells']} cells from {nih['n_test_patients']} test patients "
           f"({nih['n_parasitized']} parasitized, {nih['n_uninfected']} uninfected). Real results.")
rows = []
for name, r in nih["methods"].items():
    rows.append({"Method": name, "Threshold": round(r["threshold"], 3),
                 "Sensitivity (95% CI)": f"{pct(r['sensitivity'])} ({ci(r['sensitivity_ci'])})",
                 "Specificity (95% CI)": f"{pct(r['specificity'])} ({ci(r['specificity_ci'])})",
                 "Precision": pct(r["precision"]), "Accuracy": pct(r["accuracy"]),
                 "F1": f"{r['f1']:.3f}", "ROC-AUC": f"{r['auc']:.3f}",
                 "FN": r["FN"], "FP": r["FP"]})
st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
cnn = nih["methods"]["CNN (MobileNetV2)"]
st.caption("Wilson 95% intervals treat cells as independent. Resampling whole patients (more honest, since cells "
           f"from one slide are related) gives sensitivity {ci(cnn['sensitivity_patient_boot_ci'])}% and "
           f"specificity {ci(cnn['specificity_patient_boot_ci'])}% for the CNN.")
fig = ui.RESULTS / "figures"
c1, c2 = st.columns([3, 2])
c1.image(str(fig / "fig_roc_pr.png"), caption="ROC and precision–recall curves on test patients.")
c2.image(str(fig / "fig_reliability.png"),
         caption=f"Probability calibration: ECE {nih['calibration']['ece_before']:.3f} → "
                 f"{nih['calibration']['ece_after']:.3f} after temperature scaling.")
st.image(str(fig / "fig_confusion.png"), caption="Confusion matrices at each method's validation-chosen threshold.")
st.image(str(fig / "fig_examples.png"), caption="Examples of correct and incorrect CNN decisions (test patients).")

# ---------------- Human reader results ----------------
st.subheader("2 · Human readers vs algorithm on the same 200 cells")
key = pd.read_csv(ui.RESULTS / "human_set" / "key.csv")
reads = sorted((ui.RESULTS / "human_reads").glob("*.csv")) if (ui.RESULTS / "human_reads").exists() else []
complete = {}
for p in reads:
    d = pd.read_csv(p)
    if d["item"].nunique() >= len(key):
        complete[p.stem] = d.drop_duplicates("item", keep="last").set_index("item").loc[key["item"]]
if not complete:
    ui.note("No completed human reading sessions yet. Use the <b>Human Reader Study</b> page. "
            "Until then, no human performance is reported.", "note")
else:
    y = key["label"].to_numpy().astype(bool)
    rows, correct = [], {}
    cnn_pred = key["cnn_flag"].to_numpy().astype(bool)
    r = M.summary(y, cnn_pred)
    rows.append({"Reader": "CNN (algorithm)", "Sensitivity": f"{pct(r['sensitivity'])} ({ci(r['sensitivity_ci'])})",
                 "Specificity": f"{pct(r['specificity'])} ({ci(r['specificity_ci'])})",
                 "Accuracy": pct(r["accuracy"]), "Unsure": 0, "Median s / cell":
                 f"{nih['timing']['cnn_ms_per_cell'] / 1000:.4f}"})
    correct["CNN"] = cnn_pred == y
    for code, d in complete.items():
        ans = d["answer"].to_numpy()
        pred = ans == "parasitized"          # 'unsure' counted as flagged for review (conservative)
        pred = pred | (ans == "unsure")
        r = M.summary(y, pred)
        rows.append({"Reader": f"Human {code}", "Sensitivity": f"{pct(r['sensitivity'])} ({ci(r['sensitivity_ci'])})",
                     "Specificity": f"{pct(r['specificity'])} ({ci(r['specificity_ci'])})",
                     "Accuracy": pct(r["accuracy"]), "Unsure": int((ans == "unsure").sum()),
                     "Median s / cell": f"{np.median(d['seconds']):.2f}"})
        correct[code] = pred == y
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.caption("“Unsure” answers are counted as flagged for review, which is the safe choice in screening.")
    for code in complete:
        t = M.mcnemar(correct["CNN"], correct[code])
        st.markdown(f"- **McNemar test, CNN vs {code}:** CNN-only correct {t['a_only_correct']}, "
                    f"{code}-only correct {t['b_only_correct']}, p = {t['p_value']:.3g}")
    codes = list(complete)
    if len(codes) >= 2:
        for i in range(len(codes)):
            for j in range(i + 1, len(codes)):
                k = M.cohen_kappa(complete[codes[i]]["answer"], complete[codes[j]]["answer"])
                st.markdown(f"- **Inter-observer agreement {codes[i]} vs {codes[j]}:** Cohen's κ = {k:.2f}")
    else:
        st.caption("Inter-observer agreement (Cohen's κ) needs at least two readers.")

# ---------------- External ----------------
st.subheader("3 · External test: a different dataset (BBBC041, P. vivax)")
ext = ui.load_json("bbbc041_metrics.json")
if ext is None:
    ui.note("External evaluation not run yet (<code>scripts/eval_bbbc041.py</code>).", "note")
else:
    st.markdown(ext.get("markdown", ""))
    if "end_to_end_sensitivity" in ext:
        st.markdown(f"- **End-to-end sensitivity** (flagged / all {ext['segmentation']['infected_ref']} expert-annotated "
                    f"infected cells): **{100 * ext['end_to_end_sensitivity']:.1f}%**. Segmentation, not "
                    "classification, is the weakest link.")
    ui.note("The external run shown here is <b>after</b> two post-hoc fixes found during the first external run "
            "(a contrast-dependent focus check that rejected every field from the new camera, and a cell-size "
            "estimate confused by debris). Results after test-prompted fixes need fresh data to confirm.")
    if (fig / "fig_external.png").exists():
        st.image(str(fig / "fig_external.png"))

# ---------------- Illustrative prevalence ----------------
st.subheader("4 · Why precision falls in a real clinic (illustrative calculation)")
ui.note("<b>Illustrative, not measured.</b> The test set is about half parasitized. In a real smear, most cells "
        "are uninfected. Using the CNN's measured sensitivity and specificity, Bayes' rule predicts the precision "
        "we would expect at lower proportions of infected cells.")
pr = nih["prevalence_example"]
st.dataframe(pd.DataFrame({"Fraction of cells infected": [f"{float(k) * 100:.1f}%" for k in pr],
                           "Expected precision (PPV)": [pct(v) for v in pr.values()]}),
             hide_index=True)
st.caption("This is why the tool flags cells for human review rather than reporting a diagnosis.")
ui.footer()
