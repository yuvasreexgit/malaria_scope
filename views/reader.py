"""
Human Reader Study: blinded, timed reading of the SAME 200 held-out test cells
that the algorithm is scored on. Results are saved to results/human_reads/<code>.csv
"""
import re
import time

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

from malariascope import ui

ui.setup_page()
HS = ui.RESULTS / "human_set"
OUT = ui.RESULTS / "human_reads"
OUT.mkdir(parents=True, exist_ok=True)

ui.eyebrow("Experiment")
st.title("Human reader study")
st.markdown('<p class="ms-lead">To compare fairly, a human reads exactly the same held-out test cells as the '
            'algorithm, without seeing the answer. Each decision is timed.</p>', unsafe_allow_html=True)
ui.note("<b>Honest framing.</b> Readers here are students with brief training, looking at single-cell digital "
        "crops on a screen. This is not the same as an expert microscopist examining a whole slide under oil "
        "immersion, so the results must not be read as “microscopist accuracy”.")

if not (HS / "key.csv").exists():
    st.info("The reading set has not been generated yet (run scripts/evaluate_nih.py).")
    st.stop()
key = pd.read_csv(HS / "key.csv")

with st.expander("Reader training sheet: read this first (examples from TRAINING patients, not the test set)",
                 expanded=False):
    st.markdown(
        "- **Parasitized cell:** a distinct, sharply defined **purple/dark-red dot** (chromatin), often with a "
        "**blue ring or irregular blue body** of cytoplasm, inside the red cell. Later stages show multiple dots "
        "(schizont) or golden-brown **pigment**.\n"
        "- **Uninfected cell:** evenly pink/grey, may show a paler centre (central pallor); no discrete dark dot.\n"
        "- **Traps:** a faint smudge, a dot lying on the cell edge, uneven staining, or a platelet on top of the cell "
        "can look like a parasite. If unsure, choose *Unsure*.")
    # 8 + 8 example cells from TRAINING patients, copied into the app so it runs without the data folder
    ex_dir = ui.ROOT / "malariascope" / "assets" / "reader_examples"
    for name, title in (("parasitized", "Parasitized (training examples)"), ("uninfected", "Uninfected (training examples)")):
        st.markdown(f"**{title}**")
        cs = st.columns(8)
        for c, p in zip(cs, sorted(ex_dir.glob(f"{name}_*.png"))):
            c.image(Image.open(p), use_container_width=True)

code = st.text_input("Reader code (e.g. R1, R2; no names)", max_chars=6).strip().upper()
if not code:
    st.stop()
if not re.fullmatch(r"[A-Z0-9]{1,6}", code):
    st.error("Use letters and digits only, e.g. R1.")
    st.stop()

path = OUT / f"{code}.csv"
done = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["item", "answer", "seconds"])
# deterministic per-reader random order (Python's hash() changes between runs, so derive a seed from the code)
seed = sum((i + 1) * ord(ch) for i, ch in enumerate(code))
order = np.random.default_rng(seed).permutation(key["item"].to_numpy())
remaining = [i for i in order if i not in set(done["item"])]

st.progress(len(done) / len(key), text=f"{len(done)} of {len(key)} cells read")
if not remaining:
    ui.note(f"Reader {code} has finished all {len(key)} cells. Results are on the "
            "<b>Human vs Algorithm</b> page.", "ok")
    st.stop()

item = int(remaining[0])
row = key[key["item"] == item].iloc[0]
if st.session_state.get("shown_item") != (code, item):
    st.session_state["shown_item"] = (code, item)
    st.session_state["shown_at"] = time.time()

left, right = st.columns([1, 1])
with left:
    img = Image.open(HS / "images" / row["file"])
    st.image(img.resize((300, int(300 * img.height / img.width))), caption=f"Cell #{len(done) + 1}")
with right:
    st.write("Is this red blood cell parasitized?")

    def record(ans):
        secs = time.time() - st.session_state.get("shown_at", time.time())
        new = pd.DataFrame([{"item": item, "answer": ans, "seconds": round(secs, 2)}])
        pd.concat([done, new]).to_csv(path, index=False)
        st.session_state.pop("shown_item", None)

    st.button("Parasitized", type="primary", use_container_width=True, on_click=record, args=("parasitized",))
    st.button("Uninfected", use_container_width=True, on_click=record, args=("uninfected",))
    st.button("Unsure", use_container_width=True, on_click=record, args=("unsure",))
    st.caption("Answers are saved after every click, so you can stop and resume with the same code.")
