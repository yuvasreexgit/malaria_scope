"""
Export the running MalariaScope website to a submittable PDF.

Captures every page (and every tab) as a full-length screenshot using the
laptop's installed Chrome (Playwright, headless), runs the live demo on the
sample field, then assembles everything into
deliverables/MalariaScope_Website.pdf with a cover page and section headings.

Usage (website must be running):
    python scripts/export_website_pdf.py --url http://localhost:8501
"""
import argparse
import io
import time
from pathlib import Path

import pymupdf
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables" / "MalariaScope_Website.pdf"
SHOTS = ROOT / "deliverables" / "website_screens"
W = 1280


def settle(page, seconds=1.5):
    """Wait until Streamlit has finished running the script."""
    time.sleep(0.8)
    try:
        page.wait_for_selector('[data-testid="stStatusWidget"]', state="detached", timeout=60000)
    except Exception:
        pass
    time.sleep(seconds)


TO_TOP = """() => { document.querySelectorAll('*').forEach(e => { if (e.scrollTop) e.scrollTop = 0; });
                   window.scrollTo(0, 0); }"""


def shot(page, name, start_at=None):
    """Full-length screenshot of the main content (Streamlit scrolls inside a container).
    start_at: CSS selector; the image is cropped so it starts just above that element."""
    page.evaluate(TO_TOP)
    time.sleep(0.5)
    h = page.evaluate("""() => {
        const m = document.querySelector('[data-testid="stMainBlockContainer"]')
               || document.querySelector('.block-container');
        return Math.ceil(m.getBoundingClientRect().top + m.scrollHeight + 40);
    }""")
    page.set_viewport_size({"width": W, "height": max(800, h)})
    time.sleep(1.2)
    page.evaluate(TO_TOP)
    time.sleep(0.4)
    crop_top = 0
    if start_at:
        crop_top = int(page.evaluate(f"""() => {{
            const e = document.querySelector('{start_at}');
            return e ? Math.max(0, e.getBoundingClientRect().top - 24) : 0; }}"""))
    path = SHOTS / f"{name}.png"
    page.screenshot(path=str(path), full_page=True)
    if crop_top:
        im = Image.open(path)
        im.crop((0, crop_top, im.width, im.height)).save(path)
    page.set_viewport_size({"width": W, "height": 900})
    return path


def click_tab(page, label):
    page.get_by_role("tab", name=label).click()
    settle(page, 1.0)


def capture(url):
    SHOTS.mkdir(parents=True, exist_ok=True)
    sections = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": W, "height": 900}, device_scale_factor=1)

        def go(path):
            page.goto(f"{url}/{path}", wait_until="networkidle")
            settle(page, 2.5)

        go("")
        sections.append(("1. Home", "Project summary, the two readers being compared, the workflow and key test results.",
                         shot(page, "01_home")))

        go("analysis")
        page.wait_for_selector("text=Run pipeline", timeout=120000)       # model load
        settle(page, 1.0)
        page.get_by_role("button", name="Run pipeline").click()
        page.wait_for_selector("text=Screening triage", timeout=120000)
        settle(page, 1.5)
        page.get_by_text("Overlay the expert annotation").click()
        settle(page, 1.5)
        sections.append(("2. Image analysis: live result",
                         "Sample field (BBBC041) after quality control and the full pipeline. Orange/red = model flags; "
                         "green = expert-annotated infected cells (reference standard).", shot(page, "02_analysis_result")))
        click_tab(page, "Inspect each processing step")
        sections.append(("3. Image analysis: every processing step",
                         "White balance, denoising, CLAHE, Otsu foreground, distance transform and watershed cell labels.",
                         shot(page, "03_analysis_steps", start_at='[data-testid="stTabs"]')))
        click_tab(page, "Human verification")
        sections.append(("4. Image analysis: human verification",
                         "Each flagged cell with its neighbours and position in the field; the microscopist confirms, "
                         "rejects, or re-examines at the microscope.",
                         shot(page, "04_analysis_verify", start_at='[data-testid="stTabs"]')))

        go("pipeline")
        sections.append(("5. Analysis pipeline", "The ten steps of the algorithm and the difference between a prototype "
                         "and a validated diagnostic model.", shot(page, "05_pipeline")))

        go("comparison")
        sections.append(("6. Human vs algorithm", "Fair-comparison design, internal test results, figures, the human "
                         "reader study, the external test and the prevalence calculation.", shot(page, "06_comparison")))

        go("reader")
        sections.append(("7. Human reader study", "Blinded, timed reading of the same 200 test cells (start screen).",
                         shot(page, "07_reader")))

        go("about")
        for i, tab in enumerate(["Objectives", "Scientific principle", "Instrumentation",
                                 "Methodology & calibration", "Limitations", "References"]):
            if i:
                click_tab(page, tab)
            sections.append((f"8.{i + 1} About the project: {tab}", "", shot(page, f"08_about_{i + 1}")))
        browser.close()
    return sections


def build_pdf(sections):
    A4W, A4H = 595, 842
    M = 36
    doc = pymupdf.open()

    # cover
    pg = doc.new_page(width=A4W, height=A4H)
    pg.insert_text((M, 200), "MalariaScope", fontsize=34, fontname="tiro", color=(0.11, 0.16, 0.23))
    pg.insert_text((M, 235), "Human microscopy meets intelligent screening", fontsize=15, color=(0.16, 0.44, 0.59))
    pg.insert_text((M, 262), "Website documentation: screenshots of the working prototype", fontsize=12,
                   color=(0.35, 0.40, 0.46))
    lines = ["Project: Malaria on a Blood Smear: The Human Eye Versus an Algorithm",
             "Course: Analytical Methods and Instrumentation",
             "Author: Yuvasree, B.Tech Computing and Data Science",
             "",
             "How to run: .venv\\Scripts\\python.exe -m streamlit run app.py  ->  http://localhost:8501",
             "Stack: Python 3.12, Streamlit, OpenCV, scikit-image, PyTorch (MobileNetV2), scikit-learn",
             "",
             "Contents"] + [f"   {s[0]}" for s in sections] + [
             "",
             "All numbers shown are real results on public, de-identified datasets (NIH/NLM malaria cell images;",
             "BBBC041v1, CC BY-NC-SA 3.0). Research and teaching prototype; not a diagnostic device.",
             f"Captured {time.strftime('%d %B %Y')}."]
    y = 320
    for ln in lines:
        pg.insert_text((M, y), ln, fontsize=10.5 if ln != "Contents" else 12,
                       color=(0.11, 0.16, 0.23))
        y += 16

    # sections: scale screenshot to page width, slice into page-height chunks
    import numpy as np
    usable_w = A4W - 2 * M
    for title, desc, path in sections:
        img = Image.open(path).convert("RGB")
        arr = np.asarray(img).astype(np.int16)
        bg = arr[-5, 5]                                           # page background colour
        blank = (np.abs(arr - bg).max(axis=2) <= 10).all(axis=1)  # rows with nothing on them
        content = np.nonzero(~blank)[0]
        if len(content):                                          # trim empty space at the bottom
            img = img.crop((0, 0, img.width, min(img.height, content[-1] + 24)))
            blank = blank[: img.height]
        scale = usable_w / img.width
        first = True
        top = 0
        while top < img.height:
            pg = doc.new_page(width=A4W, height=A4H)
            y0 = M
            if first:
                pg.insert_text((M, y0 + 14), title, fontsize=14, fontname="tiro", color=(0.11, 0.16, 0.23))
                y0 += 22
                if desc:
                    pg.insert_textbox(pymupdf.Rect(M, y0, A4W - M, y0 + 30), desc, fontsize=9,
                                      color=(0.35, 0.40, 0.46))
                    y0 += 30
            else:
                pg.insert_text((M, y0 + 10), f"{title} (continued)", fontsize=9, color=(0.5, 0.55, 0.6))
                y0 += 16
            avail_h = A4H - M - y0
            slice_h = int(avail_h / scale)
            remaining = img.height - top
            if remaining <= slice_h * 1.15:
                end = img.height                       # small tail: fit it on this page (slight shrink)
            else:
                end = top + slice_h                    # cut at a blank row near the bottom, not through content
                for r in range(end, top + int(slice_h * 0.75), -1):
                    if blank[r]:
                        end = r
                        break
            part = img.crop((0, top, img.width, end))
            s = min(scale, avail_h / part.height)
            buf = io.BytesIO()
            part.save(buf, format="JPEG", quality=88)
            x0 = M + (usable_w - part.width * s) / 2
            pg.insert_image(pymupdf.Rect(x0, y0, x0 + part.width * s, y0 + part.height * s), stream=buf.getvalue())
            top = end
            first = False
    # page numbers
    for i, pg in enumerate(doc):
        if i:
            pg.insert_text((A4W / 2 - 8, A4H - 16), str(i + 1), fontsize=8, color=(0.5, 0.55, 0.6))
    OUT.parent.mkdir(exist_ok=True)
    doc.save(OUT, deflate=True, garbage=3)
    return OUT, len(doc)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8501")
    a = ap.parse_args()
    secs = capture(a.url.rstrip("/"))
    out, n = build_pdf(secs)
    print(f"saved {out}  ({n} pages)")
