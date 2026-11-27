import streamlit as st

from malariascope import ui

ui.setup_page()

ui.eyebrow("Analytical Methods and Instrumentation · Final project")
st.title("MalariaScope")
st.markdown("#### Human microscopy meets intelligent screening")
st.markdown(
    '<p class="ms-lead">A trained microscopist examining a Giemsa-stained thin blood film is still the '
    'reference method for diagnosing malaria in many clinics. It is also slow, tiring and depends on '
    'the reader\'s skill. This project builds a complete analytical workflow, from smear to result, '
    'and asks a precise question: <b>on the same expert-labelled images, how does an image-analysis '
    'algorithm compare with the human eye, and where should each be trusted?</b></p>',
    unsafe_allow_html=True)

c1, c2 = st.columns([1, 1])
with c1:
    if st.button("Open the image-analysis demo  →", type="primary", use_container_width=True):
        st.switch_page("views/analysis.py")
with c2:
    if st.button("See the human-vs-algorithm results", use_container_width=True):
        st.switch_page("views/comparison.py")

st.write("")
st.subheader("Two ways of reading the same smear")
a, b = st.columns(2)
with a:
    ui.card("The microscopist",
            "Scans the feathered edge under the 100× oil-immersion objective (~1000× total). "
            "Looks for ring forms, trophozoites, schizonts and gametocytes inside red cells, and "
            "rejects lookalikes such as platelets and stain precipitate. <br><br><b>Strengths:</b> "
            "context, species recognition, judgement. <b>Weaknesses:</b> fatigue, time, variable "
            "experience between readers.")
with b:
    ui.card("The algorithm",
            "Checks image quality, normalises colour, segments every red cell, and scores each one "
            "with a convolutional neural network trained on expert-labelled cells. Suspicious cells "
            "are <i>flagged</i> for the human.<br><br><b>Strengths:</b> fast, consistent, never "
            "tired. <b>Weaknesses:</b> only as good as its training data; can fail on new stains, "
            "cameras or species.")

st.write("")
st.subheader("The workflow at a glance")
ui.flow(["Blood sample", "Thin smear", "Methanol fixation", "Giemsa stain (pH 7.2)",
         "100× oil microscopy", "Digital image", "Quality check", "Pre-processing",
         "RBC segmentation", "Candidate detection", "CNN classification", "Human verification"])

nih = ui.load_json("nih_test_metrics.json")
if nih:
    st.write("")
    st.subheader("Key results (real, on held-out patients)")
    cnn = nih["methods"]["CNN (MobileNetV2)"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Sensitivity", f"{100 * cnn['sensitivity']:.1f}%")
    m2.metric("Specificity", f"{100 * cnn['specificity']:.1f}%")
    m3.metric("ROC-AUC", f"{cnn['auc']:.3f}")
    m4.metric("Time per cell", f"{nih['timing']['cnn_ms_per_cell']:.0f} ms")
    st.caption(f"{nih['n_test_cells']:,} cells from {nih['n_test_patients']} test patients never used for "
               "training (NIH dataset, patient-level split). Details and limitations on the Human vs Algorithm page.")

st.write("")
ui.note("<b>Positioning.</b> MalariaScope is a <b>screening and decision-support</b> prototype. "
        "It does not diagnose malaria and does not replace a trained microscopist. " + ui.DISCLAIMER)

ui.footer()
