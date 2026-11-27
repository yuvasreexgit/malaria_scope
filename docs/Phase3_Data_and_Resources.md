# MalariaScope — Phase 3: Data, Resources, and Evidence Status

## 1. What we have and what we don't

| Evidence type | Available? | How we handle it |
|---|---|---|
| Real patient slides / microscope | **No** (laptop only) | Wet-lab protocol is *described* from WHO/CDC sources, not performed |
| Real microscope images, expert-labelled | **Yes** — public datasets | NIH/NLM cell images (training + internal test); BBBC041 whole-field images (external test) |
| Trained classifier with measured performance | **Will be produced** by us on this laptop | Real numbers, reported with 95% CIs and stated limitations |
| Human reading performance | **Will be produced** by a small reading experiment | Real numbers from **non-expert student readers on digital images**, labelled as such |
| Expert microscopist performance in a clinic | **No** | Only cited from published literature, never invented |
| Clinical validation | **No** | Listed as essential future work |

## 2. Laptop and software

- **Laptop:** Intel 6th-gen Core (4 threads), ~8 GB RAM, no dedicated GPU, Windows 11, ~11 GB free disk.
- **Python:** 3.12 (installed) used in a project virtual environment; 3.15 is also installed, but 3.12 is the safer, well-tested choice.
- **Stack and why:**
  - **Streamlit** — multi-page interactive web app in pure Python; runs locally on the laptop (`streamlit run app.py`), no web-server setup.
  - **OpenCV + scikit-image** — classical image processing (QC, CLAHE, Otsu, watershed).
  - **PyTorch (CPU)** — trains a small pretrained CNN (MobileNetV2) on CPU in reasonable time.
  - **scikit-learn** — metrics, baseline model, calibration curves.
  - **Matplotlib / Plotly** — figures for the report, slides and website.
- **Compute plan:** MobileNetV2 at small input size (~96×96 px) with transfer learning; training expected to take tens of minutes to a few hours on this CPU. Models are saved so the website loads them instantly.

## 3. Datasets (details verified in References.md)
1. **NIH/NLM Malaria Cell Images:**
   - 27,558 single-cell crops, half parasitized and half uninfected, from 150 *P. falciparum* and 50 healthy patients (Bangladesh), expert-annotated.
   - Download is about **337 MB** (`cell_images.zip` from data.lhncbc.nlm.nih.gov).
   - It is publicly available, but NLM states **no dataset-specific licence**. We say that plainly and cite Rajaraman et al. 2018 as NLM asks.
   - We will check whether file names carry patient codes. If they do, they enable **patient-level splitting**.
2. **BBBC041:**
   - 1,364 whole-field images (~80,000 labelled cells, *P. vivax*), licensed CC BY-NC-SA 3.0.
   - Used for external testing of the full-image pipeline.
   - Its size will be checked before download. If it is too big for the ~11 GB of free disk, we use a documented random subset.
3. **No patient-identifiable data** are present in either dataset; we add none.

## 4. Planned splits (patient-level)
- Train 70% of patients / Validation 15% / Test 15% — fixed random seed, saved to a CSV so the split is reproducible.
- Human-reading set: stratified random sample of **200 test cells** (100 parasitized / 100 uninfected) from test patients only.

## 5. Human reading experiment (protocol)
1. Readers (Yuvasree + ideally 2 classmates) study a short training sheet built from WHO/CDC morphology descriptions (≈15 min).
2. In the website's **"Human Reader"** mode, each reader classifies the same 200 cells in random order: *Parasitized / Uninfected / Unsure*; time per cell is recorded automatically; labels hidden.
3. Results saved to CSV → sensitivity, specificity, κ agreement, time; compared with the algorithm on identical cells (McNemar's test).
4. No personal data stored other than a reader code (R1, R2, R3).

## 6. Outputs that will feed all three deliverables
- Confusion matrices, ROC/PR curves, reliability diagram, metric table with CIs, timing table, example correct/incorrect cells (including FP lookalikes), external-test comparison.
