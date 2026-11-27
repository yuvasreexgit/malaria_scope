# MalariaScope — Phase 2: Scientific Methodology and Analytical Workflow

**Project:** Malaria on a Blood Smear: The Human Eye Versus an Algorithm
**Author:** Yuvasree, B.Tech Computing and Data Science (Minor: Biological Sciences)
**Status:** Working methodology — the single source of truth for the report, slides and website.

> Citation keys like `[WHO-BMM]` are resolved to numbered Vancouver references in `docs/References.md`.

---

## 0. Study design in one paragraph

This is a **laptop-based (in silico) analytical comparison study** that uses **public, de-identified, expert-annotated microscope images** of Giemsa-stained thin blood films. The wet-lab stages (blood collection, smear preparation, staining, microscopy) are described as the **standard protocol that produced such images**; the student did **not** perform them. The computational stages (image quality control, preprocessing, segmentation, classification, evaluation) are **actually implemented and measured**. A small **human reading experiment** is run on the **same held-out test images** as the algorithm, so the two methods are compared fairly. All results are reported as **research findings on public data, not clinical performance**.

| Stage | Status in this project |
|---|---|
| A–C Sample collection, smear, staining, microscope | Described (standard WHO/CDC protocol); not performed |
| D Human analysis | Performed as a **digital image-reading experiment** by non-expert readers (clearly labelled) |
| E Digital acquisition | Described; images come from public datasets |
| F Algorithm | **Implemented, trained and tested** |
| G Calibration & QC | Optical calibration **described**; digital scale, image-QC and model-probability calibration **implemented** |
| H Comparison | **Performed** on identical test images, with confidence intervals |

---

## A. Sample collection

- **Specimen:** capillary (finger-prick) or venous peripheral blood; venous blood in EDTA if not smeared immediately. Smears should be made promptly because prolonged EDTA storage alters parasite and RBC morphology `[CDC-DPDx-SpecProc]` *(wording to be checked against the page before final report)*.
- **Biosafety:** blood is potentially infectious (malaria, HIV, hepatitis B/C). Gloves, sharps disposal, disinfection of the work surface, and labelled slides with a patient code — never a name on the image file `[WHO-BMM]`.
- **Thin film:** a small drop is placed near one end of a clean, grease-free slide; a spreader slide held at an angle is drawn back into the drop and then pushed forward smoothly to give a film that thins to a **feathered edge**, where RBCs lie in a single layer without overlapping `[WHO-BMM]` *(exact volume/angle to be checked against WHO MM-SOP-05a before final report)*.

## B. Fixation and Giemsa staining

1. **Air-dry** the film completely.
2. **Fix** the thin film with **absolute methanol** (Pasteur pipette or a ~2-second dip). Fixation keeps RBCs intact; a thick film must *not* be fixed, so its RBCs lyse `[WHO-SOP-07A]`, `[CDC-DPDx-Stain]`.
3. **Stain** with Giemsa diluted in **buffered water, pH 7.2**:
   - **Slow method:** 3% Giemsa for 45–60 min (WHO), or 2.5% for 45–60 min (CDC). Good for batches, gives cleaner staining.
   - **Rapid method:** 10% Giemsa for 8–10 min (WHO; 10–15 min when staining slides individually), or 10% for 10 min (CDC). For urgent single slides.
   - Sources: `[WHO-SOP-07A]`, `[CDC-DPDx-Stain]`.
4. **Rinse** gently with buffered water, **air-dry vertically**, and examine with immersion oil.

**Why pH 7.2 matters (analytical variable):** Giemsa is a Romanowsky stain; the balance between the basic azure/methylene-blue dyes (bind acidic DNA/RNA → purple/blue) and acidic eosin (binds basic haemoglobin → pink) depends on pH. If the pH is too acidic, everything turns too red and parasite cytoplasm is pale; if too alkaline, everything turns too blue and RBCs look grey. WHO states that pH 7.2 is ideal for showing parasite stippling, which is needed for species identification `[WHO-SOP-07A]`. This is a direct source of **colour variation** that the algorithm must cope with.

## C. Instrumentation — bright-field compound microscope

Light path: **light source → collector lens → field diaphragm → condenser + aperture (iris) diaphragm → specimen on stage → objective → tube lens/prisms → eyepiece (or camera port) → eye/sensor.**

| Component | Role | Practical setting for malaria films |
|---|---|---|
| Light source (LED/halogen) | Uniform illumination | Constant intensity; LED preferred in clinics (cool, long life) |
| Condenser | Focuses light into a cone onto the specimen | Raised near the top for oil immersion |
| Aperture (iris) diaphragm | Controls the condenser NA → trades **resolution vs contrast** | Opened to ~70–80% of objective NA; closing too far adds contrast but loses resolution and adds artefacts |
| Mechanical stage | Holds and moves slide (X–Y) | Systematic scanning of fields |
| Objectives | Primary magnification and **resolution** | 10× to locate area, **100× oil (NA ≈1.25–1.4)** to identify parasites |
| Immersion oil (n ≈ 1.515) | Matches glass refractive index → prevents refraction loss → higher NA | Required for 100× |
| Eyepiece | ×10 secondary magnification | — |
| Camera (trinocular port or phone adapter) | Digital acquisition | Fixed exposure and white balance |

**Why ~1000×?** Total magnification = objective × eyepiece = 100 × 10. Magnification alone is not enough — **resolution** decides whether a ~1 µm chromatin dot inside a 7–8 µm RBC can be seen. Abbe limit: **d = λ / (2·NA)**. With green light λ ≈ 550 nm and NA = 1.25, **d ≈ 0.22 µm**; a dry 40× objective (NA ≈ 0.65) gives d ≈ 0.42 µm, which blurs ring-form chromatin and Schüffner's dots `[NIKON-RES]`, `[NIKON-NA]`. WHO specifies immersion oil with refractive index 1.5 `[WHO-QA]`. Magnification beyond ~1000× NA is "empty magnification" — bigger, not sharper.

**Figure planned:** labelled schematic of the bright-field microscope (drawn by us, SVG).

## D. Human analysis (reference method)

A trained microscopist scans the thin film at the feathered edge using the 100× oil objective, field by field, looking for:
- **Ring forms** (blue cytoplasm ring + red chromatin dot), **trophozoites**, **schizonts** (multiple merozoites), **gametocytes** (crescent/banana-shaped in *P. falciparum*).
- **RBC changes:** enlargement and Schüffner's dots (*P. vivax/ovale*); multiply-infected RBCs and appliqué forms (*P. falciparum*).
- **Lookalikes to reject:** platelets overlying RBCs, stain precipitate, Howell–Jolly bodies, dust, bacteria, fungal spores.

Parasitaemia on a thin film = (infected RBCs / total RBCs counted) × 100 `[WHO-BMM]`. WHO requires at least **100 high-power fields** of a thick film to be examined before reporting "no malaria parasites seen" `[WHO-SOP-08]`.

**Sources of observer variability:** experience, fatigue, time pressure, stain quality, low parasite density, and subjective thresholds for "suspicious".
- Evidence on routine microscopy: in Dar es Salaam, routine laboratories reported 53% of slides positive when expert microscopy found 2%. Routine sensitivity was 71.4% and specificity 47.3% `[KAHAMA-MARO-2011]`.
- Evidence on low parasite density: WHO notes that microscopy is not sensitive for low-density parasitaemia. At an average of 1 parasite per 100 fields, there is a 34.8% probability of a false-negative result `[WHO-QA]`.
- Reader technique also changes parasite counts `[OMEARA-2006]`.

**In this project:** we cannot use a microscope, so the human arm is a **digital image-reading experiment** (Section H). The readers are **non-expert, briefly trained** students, which we state openly; their results are *not* an estimate of expert microscopist performance.

## E. Digital image acquisition

- Camera on the trinocular port (or a smartphone with an eyepiece adapter — exactly how the NIH dataset was collected `[RAJARAMAN-2018]`).
- **Fixed settings** for a whole session: manual exposure, manual white balance, fixed gain/ISO, same objective and light intensity.
- Save in **lossless (PNG/TIFF)** where possible; JPEG compression can blur fine chromatin.
- File names carry a **coded ID only** (no patient identifiers); metadata log records objective, camera settings and stain batch.

**Datasets used (public, de-identified):**
1. **NIH/NLM Malaria cell-image dataset** — 27,558 segmented single-RBC images (parasitized vs uninfected) from Giemsa-stained thin films, Chittagong Medical College Hospital, Bangladesh; expert-annotated `[RAJARAMAN-2018]`, `[NLM-DATASET]`. → used for **training and internal testing** of the classifier and for the human-reading experiment.
2. **BBBC041 (Broad Bioimage Benchmark Collection)** — 1,364 whole-field images (~80,000 cells) with a class label and bounding box for every cell: RBC and leukocyte (uninfected), ring, trophozoite, schizont and gametocyte (infected). Over 95% of cells are uninfected RBCs, which is realistic. Licence CC BY-NC-SA 3.0 (non-commercial use with attribution, so it is fine for a student project) `[BBBC041]`, `[LJOSA-2012]`. → used for **external testing** of the full whole-image pipeline on a different site, species and camera.

*Published benchmark:* on the NIH data, Rajaraman et al.'s best model (ResNet-50 features) reached **patient-level** accuracy 95.9%, sensitivity 94.7% and specificity 97.2%. Their cell-level figures were higher (98.6% accuracy) `[RAJARAMAN-2018]`. We compare against the patient-level figures because they are the more honest measure.

## F. Algorithm workflow

| # | Step | What it does | Method (implemented) |
|---|---|---|---|
| 1 | Acquisition | Load image (upload or dataset) | PNG/JPEG/TIFF, RGB |
| 2 | **Image quality assessment** | Reject images that would give unreliable output | Focus: variance of Laplacian; exposure: % clipped pixels; stain/colour cast: mean chromaticity; cell density estimate. Output: Pass / Warning / Fail with reasons |
| 3 | Preprocessing | Make images comparable across stains/cameras | Grey-world colour normalisation; resize to calibrated scale |
| 4 | Noise reduction | Remove sensor noise without erasing chromatin dots | Small Gaussian / bilateral filter |
| 5 | Contrast enhancement | Improve local contrast of stained structures | **CLAHE** on the L channel of CIELAB `[ZUIDERVELD-1994]` |
| 6 | **RBC segmentation** | Find each red cell | **Otsu threshold** `[OTSU-1979]` on a colour channel → morphological cleanup → distance transform + **watershed** to split touching cells → area/circularity filter using the pixel scale |
| 7 | **Candidate detection** | Flag stain-dense spots inside RBCs | Detect dark purple (chromatin-like) pixels inside each RBC mask. **This only prioritises cells — it never labels them as infected**, because platelets and stain precipitate are also purple |
| 8 | **Classification** | Estimate probability each RBC is parasitized | **Convolutional neural network** (MobileNetV2 transfer learning `[SANDLER-2018]`) on each cell crop; compared against a simple baseline (hand-crafted colour/texture features + logistic regression) to show *why* a learned model is needed |
| 9 | Output | Show results visually | Overlay boxes coloured by probability; counts of flagged vs not-flagged cells; estimated % flagged; image-level **triage**: "Priority review — suspicious cells found" or "No suspicious cells flagged — routine review still required" |
| 10 | **Human verification** | Expert decides | Gallery of flagged cells sorted by probability for a microscopist to confirm/reject. **The tool never outputs a diagnosis.** |

**Prototype vs validated diagnostic model (stated explicitly):**
- Steps 2–7 are classical image processing — they **cannot diagnose malaria**.
- Step 8 is a **trained research model** with **measured** performance on public data. It is still **not a validated diagnostic device**: no prospective clinical study, no regulatory review, a single training source, and mostly *P. falciparum* training images.

## G. Calibration and quality control

Two different meanings of "calibration" — kept strictly separate:

### G1. Optical / metrological calibration (the instrument)
| What | How | Why it matters |
|---|---|---|
| **Eyepiece graticule** | Align with a **stage micrometer** (e.g., 1 mm divided into 100 × 10 µm) at each objective → µm per graticule division | Measuring RBC/parasite size (e.g., enlarged RBCs in *P. vivax*) |
| **Pixel-to-micrometre scale** | Photograph the stage micrometer with the same objective/camera/zoom → **µm per pixel** | The algorithm's size filters (min/max RBC area) are set in µm, not pixels, so they transfer between cameras |
| **Illumination (Köhler)** | Set field and aperture diaphragms, centre condenser | Even background; avoids shading that changes segmentation |
| **Camera settings** | Lock exposure, white balance, gain; check against a blank-field image | Colour consistency → stable classifier input |

*In this project (no microscope):* the pixel scale of public images is **estimated** from the median diameter of segmented RBCs, assuming a normal RBC is ~7.5 µm. This is a **surrogate**, clearly labelled — a stage micrometer image is the correct method.

### G2. Quality control of the analytical process
- **Staining QC:** stain each new Giemsa batch / buffer on a **known positive control slide** alongside patient slides; check buffer pH 7.2 with a meter `[WHO-QA]`.
- **Reference slides:** a **reference slide bank** holding all local species plus slides confirmed malaria-negative (species confirmed by PCR where possible) `[WHO-QA]`. Use it for training, competency testing, and **re-checking the algorithm after any change** to the camera, stain or software (our proposal; the WHO manual covers human QA only).
- **Cross-checking:** each month, 5 weakly positive slides (20–200 trophozoites/µL) and 5 negative slides are re-examined blind `[WHO-QA]`.
- **Image QC:** automated focus/exposure/colour checks (Step F2) gate every image.

### G3. Algorithm threshold selection
- The classifier outputs a probability *p*. A cell is **flagged** if *p* ≥ *t*.
- *t* is chosen on the **validation set only** (never the test set) to reach a **target sensitivity (e.g., ≥ 95%)**, because in screening a missed infection (FN) is more dangerous than an extra review (FP).
- The ROC curve and precision–recall curve are reported so the trade-off is visible.

### G4. Model probability calibration (statistical, not optical)
- A model is *calibrated* if, among cells given *p* ≈ 0.8, about 80% are truly parasitized.
- Measured with a **reliability diagram** and **Expected Calibration Error (ECE)**; corrected with **temperature scaling** fitted on the validation set `[GUO-2017]`.
- This is why the website shows a probability **only** from the real model, and labels it "model probability (research use)".

### G5. Inter-observer variability
- Agreement between human readers is measured with **Cohen's κ** (2 readers) or **Fleiss' κ** (≥3 readers).
- The algorithm is deterministic (same image → same output), which is one of its genuine advantages — but it can be *consistently* wrong.

## H. Comparative evaluation (human vs algorithm)

### H1. Fair design
- **Same test images** for both methods: a stratified random sample from the **held-out test patients** (e.g., 200 cells: 100 parasitized, 100 uninfected — exact size set in Phase 3).
- **Reference standard:** the dataset's **independent expert annotation** (expert slide reader at Mahidol–Oxford Tropical Medicine Research Unit) `[RAJARAMAN-2018]` — neither the readers nor the algorithm define the truth.
- **Patient-level split:** train, validation and test sets contain **different patients**. Splitting by individual cell would leak near-identical cells from one patient into both training and test, inflating accuracy — a common flaw in published work.
- **Blinding & randomisation:** readers see images in random order without labels; each decision is timed by the app.
- **External test (generalisation):** the whole-image pipeline is also evaluated on BBBC041 (different site/species) to show how performance changes on unseen data.

### H2. Metrics (TP = parasitized correctly flagged; TN = uninfected correctly not flagged; FP = uninfected wrongly flagged; FN = parasitized missed)

| Metric | Formula | Plain meaning |
|---|---|---|
| Sensitivity (= Recall) | TP / (TP + FN) | Of all truly infected cells, how many were caught |
| Specificity | TN / (TN + FP) | Of all uninfected cells, how many were correctly left alone |
| Precision (PPV) | TP / (TP + FP) | When it says "infected", how often it is right |
| Accuracy | (TP + TN) / total | Overall % correct — misleading when classes are unbalanced |
| F1-score | 2·Precision·Recall / (Precision + Recall) | Balance of precision and recall |
| False-negative rate | FN / (TP + FN) | Missed infections — the most dangerous error in screening |
| False-positive rate | FP / (FP + TN) | Extra work and unnecessary worry/treatment |
| Time | seconds per cell / per image | Human: measured by app; algorithm: measured on this laptop's CPU |

- **Confusion matrix** for each method.
- **95% confidence intervals** (Wilson) for sensitivity/specificity — with 100 positives, a sensitivity of 95% has a CI of roughly ±4–5 points, so small differences are not meaningful.
- **McNemar's test** for paired comparison of human vs algorithm on the same cells.
- **Prevalence note:** precision depends on how common infection is. Test sets are balanced 50/50; in a real clinic most cells are uninfected, so precision would be much lower. We will show a worked example of this.

---

## Integrity statements (to appear in all three deliverables)
1. This is a student research project, **not a clinically approved diagnostic device**.
2. The algorithm is a **screening and decision-support tool**; it **does not replace** trained microscopists. Every flagged result requires expert confirmation, and a negative screen does not rule out malaria.
3. Wet-lab steps were **not performed**; images are from public datasets.
4. Human readers in our experiment were **non-expert students reading digital images**, not expert microscopists at a microscope.
5. Any illustrative numbers are **labelled as illustrative**.
