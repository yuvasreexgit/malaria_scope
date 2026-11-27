"""
Draw the project's explanatory diagrams (original drawings, no copyrighted art):
  results/figures/fig_microscope.png   labelled bright-field microscope + light path
  results/figures/fig_workflow.png     end-to-end analytical workflow (wet lab + digital)
  results/figures/fig_algorithm.png    algorithm architecture

Usage:  python scripts/make_diagrams.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon, Ellipse, Circle, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
INK, BLUE, PURPLE, GREY, LIGHT, AMBER = "#1d2a3a", "#2a6f97", "#8e3b8e", "#8a96a3", "#eef2f5", "#e0a030"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})


def microscope():
    fig, ax = plt.subplots(figsize=(7.2, 7.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 11); ax.axis("off")
    body = dict(fc="#dfe5ea", ec=INK, lw=1.2)
    # base and arm
    ax.add_patch(FancyBboxPatch((2.2, 0.4), 4.6, 0.7, boxstyle="round,pad=0.05", **body))
    ax.add_patch(Polygon([[5.6, 1.1], [6.6, 1.1], [6.9, 7.6], [6.2, 8.5], [4.9, 8.5], [4.9, 8.0], [5.9, 7.3]], closed=True, **body))
    # light source
    ax.add_patch(Circle((3.9, 0.9), 0.28, fc="#fff3c4", ec=INK, lw=1.2))
    # collector + field diaphragm
    ax.add_patch(Rectangle((3.35, 1.45), 1.1, 0.12, fc=GREY, ec=INK))
    # condenser
    ax.add_patch(Polygon([[3.25, 2.55], [4.55, 2.55], [4.25, 3.15], [3.55, 3.15]], closed=True, fc="#c9d3dc", ec=INK, lw=1.2))
    # iris diaphragm
    ax.add_patch(Rectangle((3.15, 2.3), 0.45, 0.1, fc=INK)); ax.add_patch(Rectangle((4.2, 2.3), 0.45, 0.1, fc=INK))
    # stage + slide
    ax.add_patch(Rectangle((2.3, 3.35), 3.9, 0.22, fc="#b8c4cf", ec=INK, lw=1.2))
    ax.add_patch(Rectangle((2.9, 3.57), 2.0, 0.08, fc="#e8f4fb", ec=BLUE, lw=1))
    ax.add_patch(Ellipse((3.9, 3.7), 0.5, 0.12, fc=AMBER, ec="none", alpha=0.8))   # oil drop
    # objective (100x oil)
    ax.add_patch(Polygon([[3.6, 3.8], [4.2, 3.8], [4.45, 4.8], [3.35, 4.8]], closed=True, fc="#d8dee4", ec=INK, lw=1.2))
    ax.add_patch(Rectangle((3.35, 4.45), 1.1, 0.08, fc="#b23a48", ec="none"))     # colour ring
    # nosepiece + tube
    ax.add_patch(FancyBboxPatch((3.1, 4.8), 1.6, 0.4, boxstyle="round,pad=0.04", **body))
    ax.add_patch(Rectangle((3.55, 5.2), 0.7, 2.7, **body))
    # head + eyepiece + camera port
    ax.add_patch(FancyBboxPatch((3.1, 7.9), 1.9, 0.8, boxstyle="round,pad=0.05", **body))
    ax.add_patch(Polygon([[3.3, 8.7], [3.8, 8.7], [3.25, 9.9], [2.75, 9.9]], closed=True, fc="#d8dee4", ec=INK, lw=1.2))
    ax.add_patch(Rectangle((4.3, 8.7), 0.45, 0.9, fc="#d8dee4", ec=INK, lw=1.2))
    ax.add_patch(FancyBboxPatch((4.05, 9.6), 0.95, 0.65, boxstyle="round,pad=0.04", fc="#2b3a4a", ec=INK))
    # focus knobs
    ax.add_patch(Circle((6.25, 3.6), 0.38, fc="#c9d3dc", ec=INK)); ax.add_patch(Circle((6.25, 3.6), 0.18, fc="#9fb0bf", ec=INK))
    # light path
    for x in (3.75, 4.05):
        ax.plot([x, x], [1.2, 3.8], color="#f2c14e", lw=2, alpha=0.9, zorder=0)
    ax.plot([3.9, 3.9], [4.8, 7.9], color="#f2c14e", lw=2.5, alpha=0.8)
    ax.plot([3.9, 3.05], [8.3, 9.8], color="#f2c14e", lw=2, alpha=0.8)
    ax.plot([3.9, 4.52], [8.3, 9.6], color="#f2c14e", lw=2, alpha=0.8)

    labels = [  # (text, point, label pos, side)
        ("Eyepiece (10×)", (3.05, 9.6), (0.2, 10.2)),
        ("Digital camera\n(trinocular port)", (4.55, 9.95), (7.2, 10.2)),
        ("Body tube / prism head", (3.9, 7.2), (0.2, 7.4)),
        ("Revolving nosepiece", (3.2, 5.0), (0.2, 5.6)),
        ("Oil-immersion objective\n100×, NA 1.25–1.4", (3.4, 4.3), (0.2, 4.5)),
        ("Immersion oil (n ≈ 1.5)", (3.75, 3.72), (0.2, 3.55)),
        ("Mechanical stage + slide", (2.4, 3.45), (0.2, 2.85)),
        ("Condenser", (3.3, 2.85), (0.2, 2.2)),
        ("Aperture (iris) diaphragm", (3.3, 2.35), (0.2, 1.65)),
        ("Field diaphragm / collector", (3.4, 1.5), (0.2, 1.05)),
        ("Light source (LED/halogen)", (3.7, 0.8), (0.2, 0.25)),
        ("Coarse / fine focus", (6.55, 3.7), (7.2, 3.3)),
        ("Arm", (6.4, 6.0), (7.2, 6.0)),
        ("Base", (6.7, 0.75), (7.2, 0.6)),
    ]
    for text, pt, pos in labels:
        ha = "left"
        ax.annotate(text, xy=pt, xytext=pos, fontsize=8.5, color=INK, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8, shrinkA=2, shrinkB=2))
    ax.text(7.2, 8.6, "Total magnification\n= 100 × 10 = 1000×\n\nResolution r = λ / (2·NA)\n"
            "λ = 550 nm, NA = 1.25\n→ r ≈ 0.22 µm", fontsize=8.5, color=BLUE, va="top",
            bbox=dict(fc=LIGHT, ec=BLUE, lw=0.8, boxstyle="round,pad=0.4"))
    ax.text(7.2, 5.1, "Light path", color="#c99a1a", fontsize=8.5, weight="bold")
    ax.plot([8.3, 8.8], [5.13, 5.13], color="#f2c14e", lw=2.5)
    fig.tight_layout()
    fig.savefig(FIG / "fig_microscope.png", dpi=200); plt.close(fig)


def box(ax, x, y, w, h, text, fc, ec, tc=INK, fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc,
            weight="bold" if bold else "normal", wrap=True)


def arrow(ax, a, b, c=GREY):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, color=c, lw=1.2))


def workflow():
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.4); ax.axis("off")
    wet = ["Peripheral\nblood sample", "Thin smear\n(feathered edge)", "Methanol\nfixation", "Giemsa stain\npH 7.2", "Bright-field\n100× oil"]
    w, h, y1 = 1.6, 0.85, 3.05
    ax.text(0.1, 4.15, "A–C  Wet laboratory and instrumentation", color=PURPLE, weight="bold", fontsize=9)
    for i, t in enumerate(wet):
        x = 0.1 + i * 1.98
        box(ax, x, y1, w, h, t, "#f6eef6", PURPLE)
        if i:
            arrow(ax, (x - 0.38, y1 + h / 2), (x, y1 + h / 2))
    # split
    ax.text(0.1, 2.42, "D  Human arm", color=PURPLE, weight="bold", fontsize=9)
    ax.text(5.7, 2.42, "E–F  Digital / algorithm arm", color=BLUE, weight="bold", fontsize=9)
    box(ax, 0.1, 1.45, 2.4, 0.9, "Microscopist reads\nslide field by field", "#f6eef6", PURPLE)
    dig = ["Camera\ncapture", "Image\nQC", "Pre-\nprocess", "RBC\nsegment.", "CNN\nscore", "Flag for\nreview"]
    for i, t in enumerate(dig):
        x = 3.0 + i * 1.17
        box(ax, x, 1.45, 0.95, 0.9, t, "#e9f1f7", BLUE, fs=8)
        if i:
            arrow(ax, (x - 0.22, 1.9), (x, 1.9))
    arrow(ax, (8.0, 3.05), (1.3, 2.35), PURPLE)
    arrow(ax, (8.6, 3.05), (3.45, 2.35), BLUE)
    box(ax, 2.5, 0.12, 5.0, 0.85, "G–H  Same expert-labelled test images → confusion matrices, sensitivity,\n"
        "specificity, precision, F1, time · calibration & QC throughout → human confirms", "#fdf6ea", AMBER, fs=8.5)
    arrow(ax, (1.3, 1.45), (3.0, 0.97), PURPLE); arrow(ax, (8.4, 1.45), (7.0, 0.97), BLUE)
    fig.tight_layout(); fig.savefig(FIG / "fig_workflow.png", dpi=200); plt.close(fig)


def algorithm():
    fig, ax = plt.subplots(figsize=(10, 2.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 2.6); ax.axis("off")
    steps = [("Acquisition", "locked exposure\n& white balance"), ("Quality check", "focus, exposure,\nillumination, cast"),
             ("Pre-processing", "white balance,\nbilateral, CLAHE"), ("Segmentation", "Otsu → fill →\nwatershed → size"),
             ("Candidates", "chromatin-like\npixels (prioritise)"), ("Classification", "MobileNetV2 +\ntemperature scaling"),
             ("Output", "overlay, counts,\ntriage message"), ("Human", "confirm / reject\neach flag")]
    w = 1.12
    for i, (t, s) in enumerate(steps):
        x = 0.08 + i * 1.24
        human = t == "Human"
        box(ax, x, 1.25, w, 0.75, t, "#f6eef6" if human else "#e9f1f7", PURPLE if human else BLUE, bold=True, fs=8.5)
        ax.text(x + w / 2, 0.85, s, ha="center", va="top", fontsize=7.5, color="#4a5666")
        if i:
            arrow(ax, (x - 0.12, 1.62), (x, 1.62))
    fig.tight_layout(); fig.savefig(FIG / "fig_algorithm.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    microscope(); workflow(); algorithm()
    print("saved diagrams to", FIG)
