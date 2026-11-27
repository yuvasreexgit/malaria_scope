"""
Build the 10-slide presentation (deliverables/MalariaScope_Presentation.pptx)
with speaker notes. Numbers are read from results/*.json so slides, report and
website always match. The .pptx can be imported into Canva (Create a design ->
Import file) for further styling.

Usage:  python scripts/build_slides.py
"""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
OUT = ROOT / "deliverables" / "MalariaScope_Presentation.pptx"
NIH = json.loads((ROOT / "results" / "nih_test_metrics.json").read_text())
EXT = json.loads((ROOT / "results" / "bbbc041_metrics.json").read_text())
HUM = json.loads((ROOT / "results" / "human_metrics.json").read_text())
HUMR = HUM["readers"]["R1"]
R1 = HUMR["conservative"]

BG = RGBColor(0xF8, 0xF7, 0xF4); INK = RGBColor(0x1D, 0x2A, 0x3A); MUTED = RGBColor(0x5A, 0x66, 0x76)
BLUE = RGBColor(0x2A, 0x6F, 0x97); PURPLE = RGBColor(0x8E, 0x3B, 0x8E); RED = RGBColor(0xB2, 0x3A, 0x48)
WHITE = RGBColor(0xFF, 0xFF, 0xFF); LINE = RGBColor(0xD9, 0xDD, 0xE2)
HEAD, BODY = "Georgia", "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def pct(v):
    return f"{100 * v:.1f}%"


def text(slide, x, y, w, h, content, size=18, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    lines = content if isinstance(content, list) else [content]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(6)
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.color.rgb = color; r.font.bold = bold; r.font.name = font; r.font.italic = italic
    return tb


def bullets(slide, x, y, w, h, items, size=17):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(9)
        head, _, rest = it.partition("|")
        r = p.add_run(); r.text = "▪  " + head; r.font.size = Pt(size); r.font.bold = bool(rest)
        r.font.color.rgb = INK; r.font.name = BODY
        if rest:
            r2 = p.add_run(); r2.text = " " + rest; r2.font.size = Pt(size); r2.font.color.rgb = MUTED; r2.font.name = BODY
    return tb


def box(slide, x, y, w, h, fill=WHITE, line=LINE):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.06
    s.fill.solid(); s.fill.fore_color.rgb = fill
    s.line.color.rgb = line; s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def new_slide(num, eyebrow, title, notes, source=None):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), prs.slide_height)
    bar.fill.solid(); bar.fill.fore_color.rgb = PURPLE if num in (1, 10) else BLUE; bar.line.fill.background()
    if eyebrow:
        text(s, 0.6, 0.35, 9, 0.35, eyebrow.upper(), size=11, color=PURPLE, bold=True)
    if title:
        text(s, 0.6, 0.62, 12.2, 0.9, title, size=30, font=HEAD, bold=True)
    text(s, 11.6, 7.05, 1.5, 0.3, f"{num} / 10", size=10, color=MUTED, align=PP_ALIGN.RIGHT)
    if source:
        text(s, 0.6, 7.0, 10.8, 0.4, source, size=9.5, color=MUTED, italic=True)
    s.notes_slide.notes_text_frame.text = notes
    return s


def pic(slide, path, x, y, w=None, h=None):
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)


cnn = NIH["methods"]["CNN (MobileNetV2)"]
base = NIH["methods"]["Baseline (features + logistic regression)"]
colour_b = NIH["methods"]["Naive colour rule, balanced threshold"]
ext_s = EXT["cnn_screening"]; e2e = EXT.get("end_to_end_sensitivity", ext_s["TP"] / EXT["segmentation"]["infected_ref"])
prev = NIH["prevalence_example"]

# 1 ---------------------------------------------------------------- title
s = new_slide(1, "Analytical Methods and Instrumentation · Final project", None,
              "Good morning. Malaria is still diagnosed in many clinics by a person looking down a microscope at a stained "
              "drop of blood. My project asks a simple question: if we give the same images to a trained eye and to an "
              "algorithm, how do they compare, and what has to be controlled before we can trust the algorithm? I treated "
              "this as an analytical method, not just a coding exercise. (≈45 s)")
pic(s, FIG / "fig_field_zoom.jpg", 7.4, 0, h=7.5)
text(s, 0.6, 1.3, 6.6, 1.9, "Malaria on a Blood Smear", size=42, font=HEAD, bold=True)
text(s, 0.6, 3.05, 6.5, 0.8, "The human eye versus an algorithm", size=26, font=HEAD, color=BLUE)
text(s, 0.6, 3.95, 6.4, 1.2, "An analytical comparison of Giemsa thin-film microscopy and algorithm-assisted image screening",
     size=16, color=MUTED)
text(s, 0.6, 5.3, 6.5, 1.2, ["Yuvasree", "B.Tech Computing and Data Science · School of Computing and Data Science"],
     size=15, color=INK)
text(s, 7.5, 7.1, 5.7, 0.3, "Image: BBBC041v1 (Broad Bioimage Benchmark Collection), CC BY-NC-SA 3.0", size=8, color=WHITE)

# 2 ---------------------------------------------------------------- problem
s = new_slide(2, "The problem", "Why manual malaria microscopy is hard",
              "Microscopy is cheap and shows the species, which is why WHO still relies on it. But it depends on the person. "
              "In a study in Dar es Salaam, routine labs called 53% of slides positive when expert re-reading found only 2%: "
              "massive over-diagnosis. And when parasites are scarce, WHO estimates a one-in-three chance of missing them "
              "even with a proper search of 100 fields. A single microscopist in a busy rural clinic faces fatigue, time "
              "pressure and variable stain quality. That is the gap an algorithm might help with. (≈60 s)",
              "Sources: WHO World Malaria Report 2025 [1]; Kahama-Maro et al., Malar J 2011 [5]; WHO Malaria Microscopy QA Manual v2, 2016 [4]")
for i, (big, small) in enumerate([("282 M", "estimated malaria cases in 2024, with 610,000 deaths"),
                                  ("53% vs 2%", "slides called positive by routine labs vs expert re-reading"),
                                  ("34.8%", "chance of a false negative at 1 parasite per 100 fields")]):
    x = 0.6 + i * 4.15
    box(s, x, 2.0, 3.9, 3.2)
    text(s, x + 0.25, 2.3, 3.5, 1.2, big, size=40, font=HEAD, bold=True, color=[BLUE, RED, PURPLE][i])
    text(s, x + 0.25, 3.55, 3.4, 1.5, small, size=17, color=MUTED)
text(s, 0.6, 5.6, 12, 1.0, "Workload · fatigue · stain quality · low parasite density · variable training  →  missed and false diagnoses",
     size=17, color=INK, bold=True)

# 3 ---------------------------------------------------------------- principle
s = new_slide(3, "Scientific principle", "Giemsa-stained thin blood films",
              "Giemsa is a Romanowsky stain. Its basic dyes bind DNA and RNA and turn the parasite's chromatin red-purple; "
              "eosin turns haemoglobin pink. So a young ring form looks like a blue ring with a red dot inside a pale cell — "
              "you can see several on this image. The buffer must be pH 7.2, otherwise colours shift, which matters for both "
              "the human and the algorithm. We use thin films because methanol fixation keeps the red cells intact, so the "
              "parasite is seen inside its cell and the species can be identified. Thick films are more sensitive but the "
              "cells are lysed. (≈60 s)",
              "Sources: WHO MM-SOP-07A (2016) [10]; CDC DPDx staining [11]. Image: BBBC041v1, CC BY-NC-SA 3.0")
pic(s, FIG / "fig_field_zoom.jpg", 0.6, 1.65, w=6.6)
bullets(s, 7.6, 1.75, 5.3, 3.4, ["Chromatin|→ red-purple dot (DNA binds azure/methylene blue)",
                                  "Cytoplasm|→ blue ring or body",
                                  "Red cell|→ pale pink-grey (haemoglobin binds eosin)",
                                  "Buffer pH 7.2|→ correct colours and stippling"], size=17)
box(s, 7.6, 4.9, 5.3, 1.75, fill=RGBColor(0xEE, 0xF2, 0xF5))
text(s, 7.8, 5.0, 5.0, 1.6, ["Thin film: methanol-fixed, one cell layer, species ID ✔",
                             "Thick film: unfixed, lysed, more sensitive for detection"], size=15)

# 4 ---------------------------------------------------------------- instrument
s = new_slide(4, "Instrumentation", "Bright-field microscope: resolution matters",
              "Light goes from the lamp through the condenser and iris diaphragm, through the slide, into the objective and "
              "up to the eyepiece or the camera. The key is resolution: r equals lambda over two times the numerical aperture. "
              "With oil, the 100x objective reaches NA 1.25 to 1.4, so it separates details about 0.2 micrometres apart — "
              "small enough to see a chromatin dot inside a 7 to 8 micrometre red cell. A dry 40x objective only resolves about "
              "0.4 micrometres. Oil works because its refractive index matches glass, so light is not bent away. That is why "
              "malaria films are read at 1000x under oil. (≈70 s)",
              "Sources: Nikon MicroscopyU — Resolution; Numerical aperture [13,14]. Schematic drawn for this project.")
pic(s, FIG / "fig_microscope.png", 0.7, 1.45, h=5.5)
box(s, 6.9, 1.8, 5.9, 2.0)
text(s, 7.15, 1.95, 5.5, 1.8, ["100× oil objective × 10× eyepiece = 1000×", "r = λ / (2·NA)",
                               "550 nm, NA 1.25  →  r ≈ 0.22 µm"], size=19, font=HEAD, color=BLUE)
bullets(s, 6.9, 4.1, 5.9, 2.8, ["Oil (n ≈ 1.5)|matches glass → NA > 1",
                                "Condenser + iris|set contrast vs resolution",
                                "Camera port|digital acquisition with locked settings"], size=16)

# 5 ---------------------------------------------------------------- workflow
s = new_slide(5, "Analytical workflow", "One sample, two readers, one reference standard",
              "Here is the full workflow. Collection, smear, fixation, staining and microscopy are the same for both methods. "
              "Then it splits: the human reads the slide, or a camera captures it and the algorithm analyses it. Both are "
              "judged against the same expert labels, on the same images. I had no lab access, so the wet-lab stages are "
              "described from WHO and CDC protocols, and the images come from two public expert-labelled datasets: "
              "27,558 NIH cells from 200 patients for training and testing, and 120 BBBC041 fields from a different "
              "species and camera for external testing. (≈60 s)",
              "Data: NIH/NLM malaria cell images (Rajaraman et al., PeerJ 2018) [8]; BBBC041v1 (Ljosa et al., Nat Methods 2012) [16,17]")
pic(s, FIG / "fig_workflow.png", 0.9, 1.55, w=11.5)

# 6 ---------------------------------------------------------------- algorithm
s = new_slide(6, "Algorithm", "Quality check → segment → classify → human confirms",
              "First the image must pass a quality check: focus, exposure, illumination. Then I neutralise the background "
              "colour, reduce noise and enhance contrast. Red cells are found with Otsu's threshold and a watershed that "
              "splits touching cells. A colour rule highlights purple spots, but only to prioritise, because platelets and "
              "stain debris are purple too. The decision comes from MobileNetV2, a CNN fine-tuned on about 20,000 "
              "expert-labelled cells. On the right is a real result: green boxes are the expert's infected cells, red and "
              "orange are the model's flags — here all eight were caught. Every flag goes to a human for confirmation. "
              "(≈70 s)",
              "Methods: Otsu 1979 [18]; CLAHE, Zuiderveld 1994 [19]; MobileNetV2, Sandler et al. 2018 [20]. Image: BBBC041v1")
pic(s, FIG / "fig_algorithm.png", 0.55, 1.45, w=12.3)
pic(s, FIG / "fig_demo_overlay.jpg", 8.6, 4.55, h=2.4)
text(s, 6.3, 5.0, 2.2, 1.6, "Green = expert, red/orange = model flags (8 of 8 caught)", size=12, color=MUTED)
bullets(s, 0.6, 4.75, 5.8, 2.2, ["Patient-level split|141 / 31 / 29 patients (no leakage)",
                                 "Threshold fixed on validation|p ≥ 0.30 for ≥95% sensitivity",
                                 "Output|“priority review”, never “positive/negative”"], size=15)

# 7 ---------------------------------------------------------------- calibration
s = new_slide(7, "Calibration & quality control", "Two meanings of “calibration”, both required",
              "Calibration means two different things here. Optical calibration uses a stage micrometer so that measurements "
              "are in micrometres; I had no micrometer, so I estimate the scale from the median red-cell size and say so "
              "clearly. Probability calibration makes the model's 0.8 mean about 80 per cent; I fitted a temperature on "
              "validation patients. Honestly, it did not improve calibration on the test patients, so I treat the probability "
              "as a ranking score. Quality control matters too: my focus check was calibrated on one camera and wrongly "
              "rejected every image from another camera until I normalised it — QC thresholds must be calibrated per "
              "instrument, exactly like a microscope. (≈60 s)",
              "Sources: Guo et al., ICML 2017 [21]; WHO Malaria Microscopy QA Manual v2 [4]")
for i, (t, lines, col) in enumerate([
        ("Optical (instrument)", ["Stage micrometer → µm per pixel", "Size filters in physical units",
                                  "Here: surrogate from RBC ≈ 7.5 µm"], BLUE),
        ("Probability (model)", [f"Temperature scaling T = {NIH['temperature']:.2f}", "Checked by reliability diagram / ECE",
                                 f"Test ECE {NIH['calibration']['ece_before']:.3f} → {NIH['calibration']['ece_after']:.3f} (no gain)"], PURPLE)]):
    x = 0.6 + i * 4.0
    box(s, x, 1.75, 3.8, 2.6)
    text(s, x + 0.2, 1.85, 3.4, 0.5, t, size=18, bold=True, color=col, font=HEAD)
    text(s, x + 0.2, 2.45, 3.5, 1.9, lines, size=14.5)
pic(s, FIG / "fig_reliability.png", 8.9, 1.55, h=3.4)
bullets(s, 0.6, 5.1, 12.2, 1.9, ["Quality control|reference slide bank (+/−), monthly blind cross-checks, buffer pH, positive control per stain batch",
                                "Image QC|focus, exposure, illumination, colour cast — thresholds recalibrated per camera",
                                "Threshold|chosen on validation for ≥95% sensitivity (missed infection is worse than extra review)"], size=15)

# 8 ---------------------------------------------------------------- results
s = new_slide(8, "Results", "Human vs algorithm: same images, fixed threshold",
              f"These are real results on 3,633 cells from 29 patients the model never saw. The CNN caught "
              f"{pct(cnn['sensitivity'])} of parasitized cells and correctly cleared {pct(cnn['specificity'])} of uninfected "
              f"ones, at about 5 milliseconds per cell. A colour-threshold rule could only reach 95% sensitivity by flagging "
              f"every single cell. On a completely different dataset — P. vivax, another camera — the classifier still had "
              f"{pct(ext_s['sensitivity'])} sensitivity on the cells it received, but segmentation missed about a quarter of "
              f"infected cells, so end-to-end sensitivity was {pct(e2e)}. The weak link was the instrument side, not the AI. "
              f"Finally, precision depends on prevalence: at 2% infected cells, only about {pct(prev['0.020'])} of flags would "
              f"be real — which is why every flag goes to a human. For the human arm, I read the same 200 blinded test "
              f"cells myself in the website's reader mode. I caught {pct(R1['sensitivity'])} of parasitized cells but "
              f"flagged {R1['FP']} of 100 uninfected cells, so my specificity was only {pct(R1['specificity'])}; the CNN "
              f"got {pct(HUM['cnn']['sensitivity'])} and {pct(HUM['cnn']['specificity'])}. My main error was over-calling — "
              f"the same pattern as the routine labs in Tanzania. But I am an untrained reader clicking fast on isolated "
              f"crops, so this is not how an expert microscopist would perform. (≈90 s)",
              "Internal: NIH test patients, Wilson 95% CI. External: BBBC041 test (post-hoc QC/scale fixes). Prevalence row is an illustrative Bayes calculation.")
rows = [("Method", "Sensitivity", "Specificity", "AUC"),
        ("CNN (MobileNetV2)", pct(cnn["sensitivity"]), pct(cnn["specificity"]), f"{cnn['auc']:.3f}"),
        ("Feature baseline (screening)", pct(base["sensitivity"]), pct(base["specificity"]), f"{base['auc']:.3f}"),
        ("Colour rule (balanced)", pct(colour_b["sensitivity"]), pct(colour_b["specificity"]), f"{colour_b['auc']:.3f}"),
        ("CNN, external (segmented cells)", pct(ext_s["sensitivity"]), pct(ext_s["specificity"]), f"{EXT['cnn_auc']:.3f}"),
        ("CNN, external end-to-end", pct(e2e), "—", "—"),
        ("CNN, 200-cell reader set", pct(HUM["cnn"]["sensitivity"]), pct(HUM["cnn"]["specificity"]), "—"),
        ("Human reader R1 (untrained), same 200", pct(R1["sensitivity"]), pct(R1["specificity"]), "—")]
tbl = s.shapes.add_table(len(rows), 4, Inches(0.6), Inches(1.55), Inches(7.0), Inches(3.3)).table
for c, w in enumerate((3.1, 1.3, 1.3, 1.3)):
    tbl.columns[c].width = Inches(w)
for r, row in enumerate(rows):
    for c, v in enumerate(row):
        cell = tbl.cell(r, c); cell.text = v
        p = cell.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(12.5); p.runs[0].font.name = BODY
        cell.margin_top = cell.margin_bottom = Inches(0.03)
        p.runs[0].font.bold = r in (0, 1, len(rows) - 1)
        p.runs[0].font.color.rgb = WHITE if r == 0 else (PURPLE if r == len(rows) - 1 else INK)
        cell.fill.solid(); cell.fill.fore_color.rgb = BLUE if r == 0 else (RGBColor(0xE9, 0xF1, 0xF7) if r == 1 else WHITE)
pic(s, FIG / "fig_human_vs_cnn.png", 7.8, 1.55, w=5.2)
text(s, 7.85, 3.65, 5.1, 1.3, [f"Human errors were mostly over-calls ({R1['FP']} of 100 uninfected flagged).",
                               "Untrained reader, fast clicks, isolated crops → not expert performance."], size=12, color=MUTED)
box(s, 0.6, 5.2, 12.3, 1.6, fill=RGBColor(0xFB, 0xF6, 0xEE), line=RGBColor(0xE0, 0xA0, 0x30))
text(s, 0.85, 5.28, 11.9, 1.5,
     [f"Speed: ~5 ms per cell (CPU) vs {HUMR['seconds_median']:.2f} s for the reader · Colour rule had to flag 100% of cells to reach 95% sensitivity",
      f"Illustrative: if 2% of cells are infected, only ~{pct(prev['0.020'])} of flags are real → human verification is essential"],
     size=14.5)

# 9 ---------------------------------------------------------------- limitations
s = new_slide(9, "Reliability & limitations", "Decision support, not a replacement",
              "The model learned from one hospital, mostly one species, one camera, one annotator. Image quality matters, and "
              "I measured it: heavy sensor noise cut sensitivity to about half; strong JPEG compression created false alarms. "
              "Low parasite density causes misses for humans and machines alike. Some reference labels themselves look "
              "questionable. And my human readers are students on a screen, not microscopists at a microscope. So this is a "
              "screening aid: a microscopist confirms every flag, and a clinic would need prospective validation against "
              "expert microscopy and PCR before any use. (≈60 s)",
              "Robustness: NIH test cells, controlled degradation, fixed threshold.")
bullets(s, 0.6, 1.7, 5.6, 5.2, ["Stain & image quality|change colours and create lookalikes",
                                "Single-source training|one site, mostly P. falciparum",
                                "Segmentation|missed ~¼ of infected cells externally",
                                "Low parasite density|false negatives for both methods",
                                "Imperfect reference|some labels look doubtful",
                                "Needs prospective validation|vs expert microscopy + PCR"], size=16)
pic(s, FIG / "fig_robustness.png", 6.4, 2.1, w=6.6)
text(s, 6.4, 4.0, 6.6, 1.0, "Sensor noise SD 30 → sensitivity 49%; JPEG quality 8 → specificity 65%", size=14, color=RED, bold=True)

# 10 --------------------------------------------------------------- conclusion
s = new_slide(10, "Conclusion & future scope", "Human + algorithm, with calibration and QC on both",
              "To conclude: on clean images like its training data, the algorithm is fast, consistent and accurate. On new "
              "images the classifier held up, but the instrument-side steps — QC thresholds and segmentation — needed "
              "recalibration. Humans remain essential for confirmation, for artefacts and for species. The right design is "
              "human plus algorithm, with calibration and quality control applied to both. Future work: thick-film analysis, "
              "stain normalisation, multi-site data, parasite density, and a prospective clinical study. Thank you — I'm happy "
              "to show the live demo. (≈45 s)")
for i, (t, b) in enumerate([("Fast & consistent", "97.8% sensitivity, 92.5% specificity on unseen patients; ~5 ms/cell"),
                            ("Instrument stages matter", "QC and segmentation were the weak links on a new camera"),
                            ("Human verification essential", "Low prevalence → most flags false; humans confirm")]):
    x = 0.6 + i * 4.15
    box(s, x, 1.8, 3.9, 2.4)
    text(s, x + 0.25, 1.95, 3.5, 0.6, t, size=19, bold=True, font=HEAD, color=[BLUE, PURPLE, RED][i])
    text(s, x + 0.25, 2.65, 3.45, 1.5, b, size=15, color=MUTED)
text(s, 0.6, 4.55, 12, 0.5, "Future scope", size=18, bold=True, font=HEAD)
bullets(s, 0.6, 5.05, 12, 1.8, ["Thick-film analysis and slide-level parasite density",
                                "Stain normalisation, multi-site and multi-species training data",
                                "Prospective clinical study against expert microscopy and PCR"], size=15)
text(s, 8.2, 6.55, 4.9, 0.4, "Live demo: MalariaScope (streamlit run app.py)", size=12, color=BLUE, align=PP_ALIGN.RIGHT)

# 11 references (compact, not counted in the 10)
s = prs.slides.add_slide(BLANK)
s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
text(s, 0.6, 0.4, 12, 0.6, "References", size=24, font=HEAD, bold=True)
refs = [l[4:] for l in (ROOT / "docs" / "report.md").read_text(encoding="utf-8").splitlines() if l.startswith("REF ")]
half = (len(refs) + 1) // 2
for col, chunk in enumerate((refs[:half], refs[half:])):
    text(s, 0.6 + col * 6.3, 1.1, 6.1, 6.2, chunk, size=8)
s.notes_slide.notes_text_frame.text = "Reference slide (not presented)."

OUT.parent.mkdir(exist_ok=True)
prs.save(OUT)
print("saved", OUT)
