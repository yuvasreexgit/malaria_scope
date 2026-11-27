"""
MalariaScope - Human Microscopy Meets Intelligent Screening
Entry point.  Run with:   streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="MalariaScope", page_icon=":material/biotech:", layout="wide",
                   initial_sidebar_state="collapsed")

pages = [
    st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("views/analysis.py", title="Image Analysis", icon=":material/biotech:"),
    st.Page("views/pipeline.py", title="Analysis Pipeline", icon=":material/account_tree:"),
    st.Page("views/comparison.py", title="Human vs Algorithm", icon=":material/compare:"),
    st.Page("views/reader.py", title="Human Reader Study", icon=":material/visibility:"),
    st.Page("views/about.py", title="About the Project", icon=":material/menu_book:"),
]
from malariascope import ui  # noqa: E402

st.logo(str(ui.ROOT / "malariascope" / "assets" / "logo.svg"), size="large")
nav = st.navigation(pages, position="top")   # website-style top bar instead of a sidebar
nav.run()
