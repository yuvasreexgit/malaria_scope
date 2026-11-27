import streamlit as st

from malariascope import ui

ui.setup_page()
ui.eyebrow("Method")
st.title("Analysis pipeline")
st.markdown('<p class="ms-lead">The algorithm mirrors the analytical workflow of the laboratory: '
            'a sample is only as good as its preparation, an image only as good as its acquisition, '
            'and a model only as good as its validation.</p>', unsafe_allow_html=True)
ui.flow(["Image acquisition", "Quality check", "Pre-processing", "RBC segmentation",
         "Candidate detection", "Classification", "Human verification"])

STEPS = [
    ("1", "Image acquisition",
     "A camera on the microscope's trinocular port (or a phone on the eyepiece) captures fields at 100× oil "
     "immersion. Exposure, white balance and gain are <i>locked</i> for the session so every image is comparable. "
     "Files are saved losslessly with a coded ID, never a patient name."),
    ("2", "Image quality assessment",
     "Sharpness is measured with the variance of the Laplacian (a blurred image has little edge energy); "
     "exposure by the fraction of clipped pixels; illumination and colour cast from the bright background. "
     "Images that fail are not interpreted, just as a microscopist would reject a badly stained or unfocused slide."),
    ("3", "Pre-processing and colour normalisation",
     "The brightest 20% of pixels (background plasma) are scaled to neutral, the digital equivalent of white-balancing "
     "on a blank field. This reduces differences between cameras and stain batches."),
    ("4", "Noise reduction",
     "A small bilateral filter smooths sensor noise while preserving edges, so a 1 µm chromatin dot is not erased."),
    ("5", "Contrast enhancement",
     "CLAHE (contrast-limited adaptive histogram equalisation) is applied to the lightness channel of CIELAB only, "
     "so local contrast improves without shifting the Giemsa colours. Used for segmentation and display; the "
     "classifier receives un-enhanced crops, matching its training data."),
    ("6", "Red blood cell segmentation",
     "Cells absorb green light, so (255 − green) separates cells from background. Otsu's method picks the "
     "threshold automatically. Holes from central pallor are filled; touching cells are split with a distance "
     "transform and watershed; objects far smaller or larger than a typical RBC are rejected using the pixel scale."),
    ("7", "Candidate detection",
     "Pixels that are darker and bluer than the cell's own average are marked as chromatin-like. This only "
     "<b>prioritises</b> cells: platelets, white-cell nuclei, Howell–Jolly bodies and stain precipitate are purple too. "
     "A colour rule on its own is not a diagnostic test, and our results show why."),
    ("8", "Classification (trained CNN)",
     "Each cell crop (96×96 px) is scored by MobileNetV2, a convolutional neural network pretrained on ImageNet and "
     "fine-tuned on expert-labelled NIH cells from <i>training patients only</i>. A temperature parameter fitted on "
     "validation patients calibrates the probability. A cell is flagged if its probability exceeds a threshold "
     "chosen on validation patients to give ≥95% sensitivity."),
    ("9", "Output",
     "An overlay of flagged cells with probabilities, counts, the flagged fraction, and a triage message: "
     "<i>priority review</i> or <i>no cells flagged, routine review still required</i>. Never “positive” or “negative”."),
    ("10", "Human verification",
     "Flagged cells are shown to the microscopist, sorted by probability, for confirmation or rejection. "
     "The human decision is the result of record."),
]
for n, title, body in STEPS:
    cls = "n h" if n == "10" else "n"
    st.markdown(f'<div class="ms-step"><div class="{cls}">{n}</div><div><b>{title}</b><br>'
                f'<span>{body}</span></div></div>', unsafe_allow_html=True)

st.write("")
st.subheader("Simple prototype vs validated diagnostic model")
a, b = st.columns(2)
with a:
    ui.card("What this project is",
            "A transparent image-processing pipeline plus a CNN trained and tested on public, expert-labelled "
            "images, with patient-level splitting, a held-out test set, an external test on a different dataset, "
            "probability calibration and confidence intervals.")
with b:
    ui.card("What it is not",
            "A validated diagnostic device. That would need prospective clinical studies at the intended sites, "
            "multiple species and stain protocols, comparison with expert microscopy and PCR, a locked model, "
            "and regulatory review.")

ui.footer()
