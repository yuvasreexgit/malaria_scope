# MalariaScope — Human Microscopy Meets Intelligent Screening

**Live demo:** https://malariascope-app.streamlit.app/
(free hosting: if the app has been asleep, the first visit takes about a minute to wake it up)

Final project, Analytical Methods and Instrumentation.
**Malaria on a Blood Smear: The Human Eye Versus an Algorithm** — Yuvasree, B.Tech Computing and Data Science (minor: Biological Sciences).

> **Research and teaching prototype. Not a medical device. It does not diagnose malaria and does not replace a trained microscopist.**

## What it does
A working website (Streamlit) that:
1. accepts a photo of a Giemsa-stained thin blood film (or a public sample field),
2. checks image quality (focus, exposure, illumination, colour cast),
3. pre-processes it (white balance, denoising, CLAHE),
4. segments every red blood cell (Otsu + distance transform + watershed),
5. scores each cell with a trained, probability-calibrated CNN (MobileNetV2),
6. flags suspicious cells for **human verification** and shows every intermediate step,
7. compares human readers and the algorithm on the **same** expert-labelled test cells.

## Technology stack (and why)
| Part | Tool | Why |
|---|---|---|
| Website | Streamlit | Interactive multi-page app in pure Python; runs on a laptop with one command |
| Image processing | OpenCV, scikit-image | Standard, well-documented classical methods (Otsu, CLAHE, watershed) |
| Deep learning | PyTorch (CPU) | Trains a small pretrained CNN without a GPU |
| Metrics / stats | scikit-learn, SciPy | ROC/PR, calibration, Wilson CIs, McNemar test |
| Figures | Matplotlib | Same figures used in report, slides and website |

## Folder structure
```
BLOOD SMEAR/
├── app.py                     # website entry point (navigation)
├── views/                     # one file per website page
│   ├── home.py  analysis.py  pipeline.py  comparison.py  reader.py  about.py
├── malariascope/
│   ├── ui.py                  # styling, shared UI blocks, cached model loader
│   ├── assets/samples/        # public sample fields for the demo (BBBC041)
│   └── core/                  # the actual science code
│       ├── quality.py         # step 2: image QC
│       ├── preprocess.py      # steps 3-5: white balance, denoise, CLAHE
│       ├── segment.py         # step 6: RBC segmentation + pixel-scale estimate
│       ├── candidates.py      # step 7: chromatin-like candidate pixels
│       ├── model.py           # step 8: MobileNetV2 classifier + temperature scaling
│       ├── cells.py           # cell crop -> model input
│       ├── pipeline.py        # steps 1-10 glued together + overlay
│       └── metrics.py         # sensitivity, specificity, CIs, ECE, kappa, McNemar
├── scripts/                   # reproducible experiment scripts (run in order)
│   ├── inspect_datasets.py  make_splits.py  train_baseline.py  train_classifier.py
│   ├── evaluate_nih.py  eval_bbbc041.py  make_diagrams.py
├── models/                    # trained weights (created by training)
├── results/                   # metrics JSON/CSV, figures, human reading set & reads
├── data/                      # raw datasets, splits, cache (not for submission)
├── docs/                      # methodology, data plan, verified references, report source, slide plan
├── deliverables/              # MalariaScope_Report.docx/.pdf, MalariaScope_Presentation.pptx
└── requirements.txt
```

## Installation (Windows, Python 3.12)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

To rebuild the report, slides or website PDF (Windows + Microsoft Office), also install the extra tools:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

The `data/` folder (raw datasets, ~5 GB) is not in the repository; the website runs without it.
Download the datasets only if you want to re-run the experiments (see Data sources).

## Run the website
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```
It opens at http://localhost:8501.

## Reproduce the experiments (optional; trained model is included)
```powershell
# 1. data: NIH cell_images.zip -> data/raw/nih ; BBBC041 malaria.zip -> data/raw/bbbc041
.\.venv\Scripts\python.exe scripts\make_splits.py        # patient-level split + cache
.\.venv\Scripts\python.exe scripts\train_baseline.py     # colour features + logistic regression
.\.venv\Scripts\python.exe scripts\train_classifier.py   # MobileNetV2, ~1.5 h on a 4-thread CPU
.\.venv\Scripts\python.exe scripts\evaluate_nih.py       # internal test metrics + figures + reading set
.\.venv\Scripts\python.exe scripts\eval_bbbc041.py       # external test on BBBC041
.\.venv\Scripts\python.exe scripts\make_diagrams.py      # schematic + workflow figures
```

## Data sources
- NIH/NLM Malaria cell images — Rajaraman S, et al. PeerJ. 2018;6:e4568. doi:10.7717/peerj.4568. Publicly available from the U.S. National Library of Medicine; no dataset-specific licence is stated.
- BBBC041v1 — Broad Bioimage Benchmark Collection (Ljosa V, et al. Nat Methods. 2012;9:637). CC BY-NC-SA 3.0.
No patient-identifiable data are used.
