"""Image Analysis page: upload -> preview -> quality check -> pipeline -> overlay -> human verification."""
import io

import cv2
import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

from malariascope import ui
from malariascope.core.pipeline import draw_overlay, run_pipeline
from malariascope.core.quality import assess_quality

ui.setup_page()
ui.eyebrow("Demonstration")
st.title("Image analysis")
st.markdown('<p class="ms-lead">Upload a photograph of a Giemsa-stained <b>thin</b> blood film '
            'taken through the 100× oil objective, or pick one of the public sample fields. '
            'Each step of the pipeline can be inspected.</p>', unsafe_allow_html=True)
ui.note(ui.DISCLAIMER, "warn")

clf = ui.load_classifier()
if clf is None:
    ui.note("No trained model file was found (<code>models/mobilenetv2_malaria.pt</code>). The demo will "
            "still run quality control, preprocessing and segmentation, but it will <b>not</b> score "
            "cells, because colour rules alone cannot tell parasites from platelets or stain debris.", "warn")

# ---------------- 1. Acquisition ----------------
st.subheader("1 · Image acquisition")
src = st.radio("Image source", ["Use a sample field (BBBC041)", "Upload my own image"], horizontal=True)
img = None
name = ""
if src.startswith("Upload"):
    up = st.file_uploader("Microscope image (PNG, JPG or TIFF)", type=["png", "jpg", "jpeg", "tif", "tiff"])
    if up is not None:
        img = np.array(Image.open(up).convert("RGB"))
        name = up.name
else:
    samples = sorted(p for p in ui.SAMPLES.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff")) \
        if ui.SAMPLES.exists() else []
    if not samples:
        st.info("No sample images found in malariascope/assets/samples.")
    else:
        choice = st.selectbox("Sample field", [s.name for s in samples])
        img = np.array(Image.open(ui.SAMPLES / choice).convert("RGB"))
        name = choice
        st.caption("Sample fields: BBBC041v1, Broad Bioimage Benchmark Collection (CC BY-NC-SA 3.0). "
                   "Note: these are P. vivax fields from a different source than the training data, "
                   "so they also test generalisation.")

if img is None:
    ui.footer()
    st.stop()

with st.expander("Calibration settings (optional)"):
    st.markdown("If you measured the image scale with a **stage micrometer** (same objective, camera and zoom), "
                "enter it here. Otherwise the scale is *estimated* from the median red-cell diameter, "
                "assuming a normal RBC is about 7.5 µm, which is only a surrogate.")
    use_cal = st.checkbox("I have a stage-micrometer calibration")
    um_per_px = st.number_input("Micrometres per pixel", min_value=0.01, max_value=5.0, value=0.10,
                                step=0.01, format="%.3f") if use_cal else None
    thr_mode = st.radio("Flagging threshold",
                        ["Validated screening threshold (≥95% sensitivity on validation patients)",
                         "Custom threshold (for teaching only)"], index=0)
    custom_thr = st.slider("Custom probability threshold", 0.05, 0.95, 0.50, 0.05) if thr_mode.startswith("Custom") else None

st.image(img, caption=f"Preview: {name}  ({img.shape[1]}×{img.shape[0]} px)", use_container_width=True)

# ---------------- 2. Quality ----------------
st.subheader("2 · Image quality assessment")
qc = assess_quality(img)
cols = st.columns(len(qc["items"]))
for c, it in zip(cols, qc["items"]):
    with c:
        st.markdown(f'<span class="ms-pill {it["status"]}">{it["status"].upper()}</span>', unsafe_allow_html=True)
        st.metric(it["name"], f'{it["value"]:.3g}')
        st.caption(it["message"])
if qc["overall"] == "fail":
    ui.note("This image <b>failed</b> quality control. A responsible system should not interpret it. "
            "You can still run the pipeline to see why it struggles.", "warn")

# ---------------- 3+. Pipeline ----------------
st.subheader("3 · Run the analysis pipeline")
if st.button("Run pipeline", type="primary"):
    with st.spinner("Pre-processing, segmenting and classifying cells..."):
        st.session_state["res"] = run_pipeline(img, clf, um_per_px=um_per_px, threshold=custom_thr)
        st.session_state["res_name"] = name
        st.session_state["verdicts"] = {}

res = st.session_state.get("res")
if res is None or st.session_state.get("res_name") != name:
    st.caption("Press **Run pipeline** to analyse this image.")
    ui.footer()
    st.stop()

tab_out, tab_steps, tab_verify = st.tabs(["Result overlay", "Inspect each processing step", "Human verification"])

with tab_out:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Red cells segmented", res.n_cells)
    if clf is not None:
        m2.metric("Cells flagged for review", res.n_flagged)
        m3.metric("Flagged fraction", f"{100 * res.n_flagged / max(res.n_cells, 1):.1f} %")
        m4.metric("Threshold used", f"{res.threshold:.3f}")
    else:
        m2.metric("Cells scored by model", "—")
    st.caption(f"Estimated RBC diameter ≈ {res.rbc_diameter_px:.0f} px → scale ≈ {res.um_per_px:.3f} µm/px "
               f"({'user calibration' if um_per_px else 'surrogate estimate'}). "
               f"Processing time on this computer: {sum(res.timings.values()):.2f} s.")
    kind = "warn" if res.n_flagged else "ok"
    ui.note(f"<b>Screening triage:</b> {res.triage()}", kind)
    show_all = st.checkbox("Show unflagged cells (grey boxes)", value=True)
    ann_file = ui.SAMPLES / "annotations.json"
    expert = None
    if ann_file.exists():
        import json
        expert = json.loads(ann_file.read_text()).get(name)
    show_ref = st.checkbox("Overlay the expert annotation (reference standard, sample fields only)",
                           value=False, disabled=expert is None)
    ov = draw_overlay(res, show_all)
    if show_ref and expert:
        s = res.image.shape[1] / img.shape[1]
        n_inf = 0
        for o in expert:
            x0, y0, x1, y1 = [int(v * s) for v in o["box"]]
            infected = o["category"] in ("ring", "trophozoite", "schizont", "gametocyte")
            n_inf += infected
            if infected:
                cv2.rectangle(ov, (x0 - 3, y0 - 3), (x1 + 3, y1 + 3), (30, 160, 60), 3)
                cv2.putText(ov, o["category"], (x0, y1 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                            (30, 140, 50), 2, cv2.LINE_AA)
        st.caption(f"Green = expert-annotated infected cells ({n_inf} in this field). "
                   "Compare with the model's orange/red flags: matches are true positives, unmatched "
                   "green boxes are missed cells, unmatched orange boxes are false alarms.")
    st.image(ov, use_container_width=True,
             caption="Orange/red boxes = flagged by the model (number = calibrated model probability). "
                     "Grey = segmented, not flagged.")
    if res.cells:
        df = pd.DataFrame([{"cell": c.idx + 1, "x": c.box[0], "y": c.box[1], "w": c.box[2], "h": c.box[3],
                            "area_px": c.area_px, "chromatin_like_fraction": round(c.candidate, 4),
                            "model_probability": None if c.prob is None else round(c.prob, 4),
                            "flagged": c.flagged} for c in res.cells])
        st.download_button("Download cell table (CSV)", df.to_csv(index=False).encode(),
                           file_name=f"malariascope_{name}.csv", mime="text/csv")
        with st.expander("Cell table"):
            st.dataframe(df, use_container_width=True, hide_index=True)

with tab_steps:
    st.markdown("Each intermediate image produced by the pipeline. Timings in seconds: " +
                ", ".join(f"{k} {v:.2f}" for k, v in res.timings.items()))
    items = list(res.steps.items())
    for i in range(0, len(items), 2):
        cs = st.columns(2)
        for c, (k, v) in zip(cs, items[i:i + 2]):
            c.image(v, caption=k, use_container_width=True)
    st.markdown("**Candidate detection (chromatin-like pixels).** Shown for transparency only. "
                "Purple pixels also come from platelets, white cells and stain precipitate, so this "
                "score is used to *prioritise*, never to decide.")
    if res.cells:
        top = sorted(res.cells, key=lambda c: -c.candidate)[:8]
        cs = st.columns(8)
        for c, cell in zip(cs, top):
            x, y, w, h = cell.box
            c.image(res.image[y:y + h, x:x + w], caption=f"cand {cell.candidate:.2f}", use_container_width=True)

with tab_verify:
    if clf is None:
        st.info("Verification needs model flags; no model is loaded.")
    else:
        flagged = sorted([c for c in res.cells if c.flagged], key=lambda c: -c.prob)
        st.markdown(f"**{len(flagged)} flagged cell(s)**, highest model probability first.")
        ui.note("<b>How review works in practice.</b> The screen is only a <i>pointer</i>. The algorithm says "
                "<i>where</i> to look; the microscopist goes back to that cell on the slide (100× oil), uses the "
                "fine focus, checks for a chromatin dot <i>with</i> blue cytoplasm, looks at neighbouring cells and "
                "more fields, and only then decides. A doubtful object is never called from a photo: mark it "
                "<b>Unsure</b> and confirm at the microscope, on the thick film, or with an RDT/PCR.")
        verd = st.session_state.setdefault("verdicts", {})
        H, W = res.image.shape[:2]
        for row in range(0, len(flagged), 2):
            cs = st.columns(2, gap="large")
            for c, cell in zip(cs, flagged[row:row + 2]):
                x, y, w, h = cell.box
                pad = int(0.9 * max(w, h))                      # keep neighbouring cells for context
                y0, x0 = max(0, y - pad), max(0, x - pad)
                y1, x1 = min(H, y + h + pad), min(W, x + w + pad)
                ctx = res.image[y0:y1, x0:x1].copy()
                lw = max(2, round(res.rbc_diameter_px / 30))
                cv2.rectangle(ctx, (x - x0 - 3, y - y0 - 3), (x - x0 + w + 3, y - y0 + h + 3), (230, 60, 30), lw)
                ctx = cv2.resize(ctx, (420, int(420 * ctx.shape[0] / max(ctx.shape[1], 1))),
                                 interpolation=cv2.INTER_CUBIC)
                cx, cy = x + w // 2, y + h // 2
                c.image(ctx, caption=f"Cell {cell.idx + 1} · model probability {cell.prob:.2f} · "
                                     f"position in field: {100 * cx / W:.0f}% across, {100 * cy / H:.0f}% down")
                verd[cell.idx] = c.radio(
                    f"Decision for cell {cell.idx + 1}",
                    ["Not yet reviewed", "Confirm parasite", "Reject (platelet / stain / artefact)",
                     "Unsure: re-examine at the microscope"],
                    key=f"v{cell.idx}", label_visibility="collapsed")
        if flagged:
            vals = [verd.get(c.idx, "Not yet reviewed") for c in flagged]
            n_conf = vals.count("Confirm parasite")
            n_rej = sum(v.startswith("Reject") for v in vals)
            n_uns = sum(v.startswith("Unsure") for v in vals)
            st.markdown(f"Confirmed: **{n_conf}** · Rejected: **{n_rej}** · Re-examine at microscope: **{n_uns}** · "
                        f"Pending: **{len(flagged) - n_conf - n_rej - n_uns}**")
            if n_conf + n_rej + n_uns == len(flagged):
                ui.note("All flags reviewed. The <b>human decision</b>, not the model score, is the result of "
                        "record; cells marked Unsure go back to the microscope before anything is reported.", "ok")

ui.footer()
