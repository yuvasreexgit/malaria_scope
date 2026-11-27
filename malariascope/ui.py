"""Shared look-and-feel, cached loaders and reusable UI blocks for the website."""
import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "mobilenetv2_malaria.pt"
RESULTS = ROOT / "results"
SAMPLES = ROOT / "malariascope" / "assets" / "samples"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,500;8..60,650&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"], .stMarkdown, p, li, label { font-family: 'Inter', system-ui, sans-serif; }
h1, h2, h3 { font-family: 'Source Serif 4', Georgia, serif !important; letter-spacing: -0.01em; color: #1d2a3a; }
h1 { font-weight: 650 !important; }
.block-container { padding-top: 5rem; max-width: 1180px; }
.ms-eyebrow { font-size: 0.78rem; letter-spacing: 0.14em; text-transform: uppercase; color: #8e3b8e; font-weight: 600; margin-bottom: 0.2rem; }
.ms-lead { font-size: 1.12rem; line-height: 1.6; color: #3a4757; max-width: 760px; }
.ms-card { background: #ffffff; border: 1px solid #e3e6ea; border-radius: 10px; padding: 1.1rem 1.2rem; height: 100%; }
.ms-card h4 { font-family: 'Source Serif 4', Georgia, serif; margin: 0 0 0.4rem 0; font-size: 1.08rem; color: #1d2a3a; }
.ms-card p { margin: 0; color: #4a5666; font-size: 0.93rem; line-height: 1.5; }
.ms-note { border-left: 3px solid #c9852b; background: #fbf6ee; padding: 0.7rem 0.95rem; border-radius: 0 8px 8px 0; color: #5a4520; font-size: 0.92rem; margin: 0.6rem 0 1rem 0; }
.ms-warn { border-left: 3px solid #b23a48; background: #fbf0f1; padding: 0.7rem 0.95rem; border-radius: 0 8px 8px 0; color: #6b1f2a; font-size: 0.92rem; margin: 0.6rem 0 1rem 0; }
.ms-ok { border-left: 3px solid #2f7d5b; background: #eef7f2; padding: 0.7rem 0.95rem; border-radius: 0 8px 8px 0; color: #1f4f3a; font-size: 0.92rem; margin: 0.6rem 0 1rem 0; }
.ms-step { display:flex; gap:0.8rem; align-items:flex-start; padding:0.75rem 0; border-bottom:1px dashed #d9dde2; }
.ms-step .n { flex:0 0 2rem; height:2rem; border-radius:50%; background:#2a6f97; color:#fff; display:flex; align-items:center; justify-content:center; font-weight:600; font-size:0.9rem; }
.ms-step .n.h { background:#8e3b8e; }
.ms-step b { color:#1d2a3a; }
.ms-step span { color:#4a5666; font-size:0.93rem; }
.ms-flow { display:flex; flex-wrap:wrap; gap:0.35rem; align-items:center; margin: 0.6rem 0 1rem 0; }
.ms-flow .s { background:#fff; border:1px solid #cfd6de; border-radius:999px; padding:0.3rem 0.8rem; font-size:0.85rem; color:#1d2a3a; }
.ms-flow .s.h { border-color:#8e3b8e; color:#8e3b8e; font-weight:600; }
.ms-flow .a { color:#9aa5b1; }
.ms-pill { display:inline-block; padding:0.1rem 0.55rem; border-radius:999px; font-size:0.78rem; font-weight:600; }
.ms-pill.pass { background:#e3f2ea; color:#2f7d5b; } .ms-pill.warn { background:#fbefdc; color:#9a6413; } .ms-pill.fail { background:#f8e1e4; color:#b23a48; }
.ms-footer { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid #e3e6ea; color:#7a8594; font-size:0.8rem; }
[data-testid="stMetricValue"] { font-family: 'Source Serif 4', Georgia, serif; }
/* look like a site, not a notebook: hide Streamlit chrome */
#MainMenu, [data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], footer { display: none !important; }
[data-testid="stHeader"] { background: #ffffff; border-bottom: 1px solid #e3e6ea; }
.ms-brand { display:flex; gap:0.6rem; align-items:center; padding:0.2rem 0 1rem 0; border-bottom:1px solid #dfe3e8; margin-bottom:0.6rem; }
.ms-brand .dot { width:14px; height:14px; border-radius:50%; background: radial-gradient(circle at 35% 35%, #c47bc4, #8e3b8e); flex:0 0 14px; }
.ms-brand b { font-family:'Source Serif 4', Georgia, serif; font-size:1.15rem; color:#1d2a3a; display:block; }
.ms-brand small { color:#6b7684; font-size:0.75rem; }
.ms-footer { text-align:center; }
.ms-refs { font-size:0.88rem; color:#3a4757; line-height:1.55; padding-left:1.4rem; }
.ms-refs li { margin-bottom:0.45rem; }
</style>
"""

DISCLAIMER = ("Research and teaching prototype. Not a medical device and not a diagnosis. "
              "Every flagged cell must be confirmed by a trained microscopist; a field with "
              "no flags does not rule out malaria.")


def setup_page():
    st.markdown(CSS, unsafe_allow_html=True)


def eyebrow(text):
    st.markdown(f'<div class="ms-eyebrow">{text}</div>', unsafe_allow_html=True)


def note(text, kind="note"):
    st.markdown(f'<div class="ms-{kind}">{text}</div>', unsafe_allow_html=True)


def card(title, body):
    st.markdown(f'<div class="ms-card"><h4>{title}</h4><p>{body}</p></div>', unsafe_allow_html=True)


def flow(steps, human_last=True):
    parts = []
    for i, s in enumerate(steps):
        cls = "s h" if (human_last and i == len(steps) - 1) else "s"
        parts.append(f'<span class="{cls}">{s}</span>')
        if i < len(steps) - 1:
            parts.append('<span class="a">&rarr;</span>')
    st.markdown(f'<div class="ms-flow">{"".join(parts)}</div>', unsafe_allow_html=True)


def footer():
    st.markdown('<div class="ms-footer">MalariaScope &middot; student research prototype &middot; '
                'not a diagnostic device</div>', unsafe_allow_html=True)


def brand_sidebar():
    """Small brand block at the top of the sidebar (called once from app.py)."""
    st.sidebar.markdown(
        '<div class="ms-brand"><span class="dot"></span><div><b>MalariaScope</b>'
        '<small>Human microscopy meets intelligent screening</small></div></div>',
        unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading trained model...")
def load_classifier():
    if not MODEL_PATH.exists():
        return None
    from malariascope.core.model import CellClassifier
    return CellClassifier(MODEL_PATH)


@st.cache_data
def load_json(name):
    p = RESULTS / name
    return json.loads(p.read_text()) if p.exists() else None
