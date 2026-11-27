import streamlit as st

from malariascope import ui

ui.setup_page()
ui.eyebrow("About")
st.title("About the project")
st.markdown('<p class="ms-lead"><b>Malaria on a Blood Smear: The Human Eye Versus an Algorithm.</b> '
            'Final project for Analytical Methods and Instrumentation. Yuvasree, B.Tech Computing and Data '
            'Science (minor in Biological Sciences).</p>', unsafe_allow_html=True)

t1, t2, t3, t4, t5, t6 = st.tabs(["Objectives", "Scientific principle", "Instrumentation",
                                  "Methodology & calibration", "Limitations", "References"])
with t1:
    st.markdown("""
1. Describe a complete analytical workflow for malaria diagnosis by Giemsa-stained thin-film microscopy, from
   blood collection to interpretation.
2. Explain the instrumentation (bright-field microscope, oil immersion, digital acquisition) and the calibration
   and quality-control steps that make results trustworthy.
3. Build and validate an algorithm-assisted screening pipeline on public expert-labelled images, with
   patient-level splitting and an external test.
4. Compare human readers and the algorithm fairly on the same images, using sensitivity, specificity,
   precision, F1, confusion matrices and time.
5. Interpret the results honestly, positioning the algorithm as decision support, not a replacement.
""")
with t2:
    st.markdown("""
**Malaria** is caused by *Plasmodium* parasites transmitted by female *Anopheles* mosquitoes. In the blood, the
parasites develop inside red blood cells (ring → trophozoite → schizont; some form gametocytes), so they can be
seen directly on a stained blood film.

**Giemsa** is a Romanowsky stain: basic azure/methylene-blue dyes colour acidic DNA/RNA purple-blue, and eosin
colours basic haemoglobin pink. Parasite chromatin appears as a red-purple dot, and cytoplasm as blue. Diluted in
buffered water at **pH 7.2**, the stain shows the stippling needed for species identification (WHO MM-SOP-07A).

**Thin vs thick films.** A thick film concentrates blood and is more sensitive for detection; a methanol-fixed
thin film keeps red cells intact in a monolayer, so parasites can be seen *inside* cells and species identified.
This project analyses thin films.
""")
with t3:
    sch = ui.RESULTS / "figures" / "fig_microscope.png"
    if sch.exists():
        st.image(str(sch), caption="Labelled schematic of a bright-field compound microscope (drawn for this project).")
    st.markdown("""
Light travels **source → collector → field diaphragm → condenser and aperture (iris) diaphragm → specimen on the
stage → objective → eyepiece or camera**. The **100× oil-immersion objective** with a **10× eyepiece** gives
**1000×**. What really matters is **resolution**: r = λ / (2·NA). With green light (λ ≈ 550 nm) and NA 1.25,
r ≈ 0.22 µm, fine enough to see the chromatin dot of a ring form inside a 7–8 µm red cell. Immersion oil
(n ≈ 1.5, matching glass) is what allows NA above 1.
""")
with t4:
    st.markdown("""
**Two different kinds of calibration.**

| | Optical / metrological | Model probability |
|---|---|---|
| What | µm per eyepiece division; µm per image pixel | Agreement between predicted probability and observed frequency |
| How | Stage micrometer at each objective; photograph it with the camera | Temperature scaling fitted on validation patients |
| Why | Size measurements and size filters in physical units | So a “0.8” really means ~80% chance |

**Quality control.** Positive and negative reference slides with each stain batch; buffer pH check; blind
cross-checking of a sample of slides (WHO QA manual); automated image QC (focus, exposure, illumination,
colour cast) before any interpretation.

**Threshold selection.** The flagging threshold is chosen on validation patients for ≥95% sensitivity,
because missing an infection is worse than an extra review.
""")
with t5:
    st.markdown("""
- Poor or uneven staining (wrong pH, old stain, precipitate) changes colours and creates parasite lookalikes.
- Image quality (focus, exposure, compression) strongly affects performance.
- Parasites can be hard to distinguish from platelets, stain precipitate, Howell–Jolly bodies and debris.
- Species look different; the model was trained mostly on *P. falciparum* from one hospital.
- Dataset bias: one site, one camera type, one expert annotator; class balance unlike real smears.
- Low parasite density produces false negatives for humans and algorithms alike.
- A model trained on one dataset may not generalise to another clinic, as the external test shows.
- Human experts also make interpretative errors; inter-observer variability is real.
- Readers in our study were non-experts reading digital crops, not microscopists at a microscope.
- **Independent prospective clinical validation is necessary before any deployment.**
""")
with t6:
    import html
    import re
    src = ui.ROOT / "docs" / "report.md"
    refs = [re.sub(r"^\d+\.\s*", "", l[4:]) for l in src.read_text(encoding="utf-8").splitlines()
            if l.startswith("REF ")] if src.exists() else []
    st.markdown("Sources used in this project (Vancouver style, as in the written report).")
    st.markdown('<ol class="ms-refs">' + "".join(f"<li>{html.escape(r)}</li>" for r in refs) + "</ol>",
                unsafe_allow_html=True)
    st.caption("Images: NIH/NLM malaria cell dataset and BBBC041v1 (Broad Bioimage Benchmark Collection, "
               "CC BY-NC-SA 3.0).")

ui.footer()
