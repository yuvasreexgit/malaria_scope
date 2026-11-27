# Malaria on a Blood Smear: The Human Eye Versus an Algorithm
### An analytical comparison of Giemsa-stained thin-film microscopy and algorithm-assisted image screening

Yuvasree · B.Tech Computing and Data Science (Minor: Biological Sciences) · School of Computing and Data Science
Course: Analytical Methods and Instrumentation · [Professor] · [Date]

---

## Abstract
*(written last, once results are final)*

---

## 1. Introduction and background

Malaria is still one of the most important infectious diseases in the world. WHO estimates that there were about 282 million cases and 610,000 deaths in 2024. The WHO African Region carried about 94% of the cases and 95% of the deaths, and three quarters of the deaths in that region were in children under five [1,2]. The disease is caused by protozoan parasites of the genus *Plasmodium*, which are passed between people by the bite of infected female *Anopheles* mosquitoes. Five species regularly infect humans: *P. falciparum*, *P. vivax*, *P. ovale*, *P. malariae* and *P. knowlesi* [3]. After a stage in the liver, the parasites invade red blood cells (RBCs) and multiply inside them, passing through ring, trophozoite and schizont stages before the cell bursts and releases new parasites. Some parasites become gametocytes, the stage that is taken up by mosquitoes [3]. Because the parasite lives inside the red cell, it can be seen directly on a stained blood film.

WHO recommends that every suspected case be confirmed with a parasite-based test, either microscopy or a rapid diagnostic test (RDT), before treatment [2,4]. Light microscopy of Giemsa-stained blood films is still described as the "gold standard" [3]. It is inexpensive per slide, it can identify the species, and it can estimate parasite density, which RDTs cannot do [5]. However, it is only as good as the person using it. In routine practice, slides can be misread in both directions. In one study of health facilities in Dar es Salaam, routine laboratories reported 53% of slides as positive when expert re-reading found only 2% positive, giving a routine-microscopy specificity of 47.3% [6]. Parasite counts also vary with the reader's technique [7]. Very low parasite densities are easily missed. WHO's quality-assurance manual estimates a 34.8% chance of a false-negative result when there is, on average, only one parasite per 100 microscope fields [4].

Digital image analysis has been studied as a way to support microscopists. A microscope camera, or even a smartphone held to the eyepiece, can capture fields that software then screens for infected cells [8]. Convolutional neural networks (CNNs) trained on expert-labelled cell images have reported high accuracy on public datasets [9]. These reports also raise analytical questions. How was the reference standard defined? Were cells from the same patient in both training and test sets? Is the model's "confidence" meaningful? Would it still work on images from a different clinic? This project treats the algorithm as an analytical method that has to be calibrated, quality-controlled and validated like any other.

## 2. Problem statement and objectives

A rural clinic relies on one trained microscopist. A start-up proposes software that screens digital images of the same smears and flags cells that may be infected. The question is not whether the software is "better than humans", but **how the two methods compare on the same expert-labelled images, what each one gets wrong, and under what controls the software could be trusted as a screening aid.**

Objectives:
1. Describe the complete analytical workflow, from blood collection, thin-film preparation and Giemsa staining to bright-field microscopy and interpretation.
2. Explain the instrumentation and the calibration and quality-control steps on which a reliable result depends.
3. Implement an image-analysis pipeline with image quality control, preprocessing, red-cell segmentation and a trained CNN classifier, using public, de-identified, expert-annotated images.
4. Evaluate the algorithm honestly on held-out patients and on an independent external dataset, and compare it with human readers on identical images.
5. Interpret the results in terms of screening risk (false negatives against false positives) and state the limitations clearly.

Scope note: no laboratory work was done. Stages A–D of the workflow are described from WHO and CDC protocols. All computational stages were implemented and measured on a laptop using public data.

## 3. Scientific principle of Giemsa-stained thin-film microscopy

**Giemsa staining.** Giemsa is a Romanowsky-type stain. It is a mixture of basic dyes (methylene blue and its oxidation product azure B) and an acidic dye (eosin). The basic dyes bind to acidic structures such as DNA and RNA, and eosin binds to basic structures such as haemoglobin [10]. In a correctly stained film, parasite chromatin appears as a red-purple dot, parasite cytoplasm appears blue, and RBCs appear pale pink to grey. A ring-form trophozoite therefore looks like a small blue ring with a dark red dot inside a pink cell. The colour balance depends on pH. WHO specifies stain diluted in buffered water at pH 7.2, the pH at which the parasite stippling needed for species identification shows best [11]. A wrong pH shifts the whole film towards red or blue, and old or unfiltered stain leaves precipitate that can look like parasites. Stain chemistry is therefore a real source of analytical error, for humans and algorithms alike.

**Thin versus thick films.** A thick film is a concentrated drop of unfixed blood. The RBCs lyse during staining, so many parasites can be searched in a small area, which makes it the more sensitive film for detection. A thin film is spread into a single layer and fixed with methanol, so the RBCs stay intact [11,12]. This allows the parasite to be seen *inside* its host cell, together with cell changes such as enlargement or Schüffner's dots that help with species identification. Thin films are also what cell-level image analysis needs, because each RBC can be isolated and classified. This project analyses thin films, while recognising that a full clinical workflow uses both kinds.

**What the microscopist looks for.** The reader examines the thin, single-layer region near the feathered edge with the 100× oil-immersion objective. They look for ring forms, trophozoites, schizonts and gametocytes inside RBCs. They must also reject lookalikes such as platelets lying over a cell, stain precipitate, Howell–Jolly bodies and dirt [10]. WHO protocols require at least 100 high-power fields of a thick film to be examined before a slide can be reported as "no malaria parasites seen" [5]. This explains why careful microscopy is slow.

## 4. Materials, instruments and methods

### 4.1 Sample collection and slide preparation (described protocol)
Peripheral blood is collected by finger-prick, or by venepuncture into EDTA when it cannot be smeared at once, using standard biosafety precautions (gloves, sharps disposal, surface disinfection, coded slide labels) [10]. A small drop is spread with a second slide to make a thin film with a feathered edge, which is then air-dried. The film is fixed in absolute methanol for about two seconds and then stained with Giemsa diluted in pH 7.2 buffer. Table 1 summarises the two standard staining regimes. The slide is rinsed gently with buffered water and dried vertically before oil is applied.

**Table 1.** Giemsa staining conditions for malaria blood films recommended by WHO and CDC.
| Method | WHO [11] | CDC [12] | Typical use |
|---|---|---|---|
| Slow | 3% Giemsa, 45–60 min | 2.5% Giemsa, 45–60 min | Batches; cleaner staining |
| Rapid | 10% Giemsa, 8–10 min | 10% Giemsa, 10 min | Single urgent slides |
| Buffer / fixation | pH 7.2; thin film fixed in methanol | pH 7.2; thin film fixed in methanol | — |

### 4.2 Instrumentation: the bright-field compound microscope
Figure 1 shows the light path. Light from an LED or halogen source passes through the collector and field diaphragm. The condenser then focuses it into a cone on the specimen, and the aperture (iris) diaphragm controls the width of that cone. Light that passes through the stained film is collected by the objective, magnified again by the eyepiece, or sent to a camera on the trinocular port. Total magnification is the product of the objective and eyepiece magnifications, so a 100× objective with a 10× eyepiece gives 1000×.

Magnification alone does not make details visible. What matters is resolution, the smallest distance at which two points can still be seen as separate. A common form is r = λ/(2·NA), where λ is the wavelength and NA is the objective's numerical aperture [13]. A ring-form chromatin dot is only a small fraction of a 7–8 µm RBC. With green light (λ ≈ 550 nm) and a 100× oil objective of NA 1.25, r ≈ 0.22 µm. A dry 40× objective of NA 0.65 gives about 0.42 µm, which is not enough to resolve such small structures reliably. An NA above 1 is only possible because immersion oil (refractive index about 1.5, matching glass) fills the gap between slide and lens. Without oil, light would be refracted away at the glass–air boundary. Oil objectives reach a practical maximum NA of about 1.4 [14]. This is why malaria films are read at about 1000× under oil. Further magnification would make the image bigger but not sharper ("empty magnification").

**Figure 1.** Labelled schematic of a bright-field compound microscope set up for oil-immersion examination of a malaria thin film, showing the light path and the camera port used for digital acquisition. *(fig_microscope.png)*

### 4.3 Digital image acquisition and datasets
For digital analysis, a camera on the trinocular port, or a smartphone with an eyepiece adapter, captures fields at 100× oil. Exposure, white balance and gain are locked for the session so that every image is acquired under the same conditions. Images are stored losslessly under a coded identifier with no patient details. Two public, de-identified datasets were used (Table 2).

**Table 2.** Public image datasets used in this study.
| | NIH/NLM malaria cell images [9,15] | BBBC041v1 [16,17] |
|---|---|---|
| Content | 27,558 single-RBC crops (13,779 parasitized, 13,779 uninfected) | 1,364 whole-field images, ~80,000 cells with boxes |
| Source | 150 *P. falciparum*-infected and 50 healthy patients, Chittagong Medical College Hospital, Bangladesh; smartphone on light microscope | *P. vivax* infections; classes RBC, leukocyte, ring, trophozoite, schizont, gametocyte |
| Reference labels | Expert slide reader, Mahidol–Oxford Tropical Medicine Research Unit | Expert-annotated bounding boxes |
| Use here | Training, validation, internal test, human reader study | External test of the whole-field pipeline |
| Licence | Public; no dataset-specific licence stated | CC BY-NC-SA 3.0 |

### 4.4 Algorithm design
The pipeline (Figure 2, Figure 3) has ten steps.

*(1) Acquisition* is described above. *(2) Image quality assessment* checks four things before any interpretation. Sharpness is measured as the variance of the Laplacian; exposure as the fraction of clipped pixels; illumination as the brightness of the background; and white balance as the colour cast of the background. Each check returns pass, warn or fail with a plain-language reason. *(3) Preprocessing* scales the colour channels so that the brightest 20% of pixels (background plasma) become neutral, which is the digital equivalent of white-balancing on a blank field. *(4) Noise reduction* uses a small bilateral filter, which smooths sensor noise without blurring edges, so that tiny chromatin dots are kept. *(5) Contrast enhancement* applies CLAHE (contrast-limited adaptive histogram equalisation) [19] to the lightness channel of CIELAB only, so Giemsa hues are not shifted.

*(6) RBC segmentation* uses the fact that stained cells absorb green light, so (255 − green) is high inside cells and low in the background. Otsu's method [18] chooses the threshold automatically. Holes left by central pallor are filled, specks are removed by morphological opening, and touching cells are separated with a distance transform followed by marker-based watershed. Objects smaller than 0.3× or larger than 3× the area of a typical RBC are rejected. *(7) Candidate detection* marks pixels that are darker and bluer than the cell's own average as "chromatin-like". This step is only used to prioritise and explain. Platelets, white-cell nuclei and stain precipitate are also purple, so a colour rule cannot decide infection on its own. Section 5 tests exactly this.

*(8) Classification* is done by MobileNetV2 [20], a compact CNN pretrained on ImageNet and fine-tuned on 96 × 96-pixel cell crops. Training used random 90° rotations, flips and small brightness and colour-gain changes, which imitate stain and camera variation. The epoch with the best validation ROC-AUC was kept. For comparison, a classical baseline was also trained: 27 hand-crafted colour and texture features with logistic regression. *(9) Output* is an overlay that marks flagged cells with their probability, the number and fraction of flagged cells, and a triage message. The message is either "priority review" or "no cells flagged; routine review still required". It never says "positive" or "negative". *(10) Human verification* presents flagged cells, sorted by probability, for the microscopist to confirm or reject, and the human decision is the result of record.

It is important to separate two things. Steps 2–7 are a simple image-processing prototype that cannot diagnose malaria. Step 8 is a trained model with measured performance, but it is still not a validated diagnostic device.

**Figure 2.** End-to-end analytical workflow, from the wet laboratory (A–C) through the human (D) and digital (E–F) arms to the common evaluation (G–H). *(fig_workflow.png)*
**Figure 3.** Architecture of the MalariaScope screening algorithm. *(fig_algorithm.png)*

### 4.5 Calibration and quality assurance
The word "calibration" has two unrelated meanings in this project, and Table 3 keeps them apart.

**Table 3.** Optical calibration and model probability calibration compared.
| | Optical / metrological calibration | Model probability calibration |
|---|---|---|
| What is calibrated | Length scale: µm per eyepiece-graticule division; µm per image pixel | Agreement between predicted probability and observed frequency |
| How | Image a stage micrometer (e.g. 1 mm in 10 µm divisions) with the same objective, camera and zoom | Fit a single temperature T on validation-patient logits (p = σ(z/T)) [21] |
| Why it matters | Cell size limits and measurements are in physical units, so they transfer between cameras | A "0.8" should mean about 80% of such cells are infected; this is needed before any threshold is trusted |
| Checked by | Re-measuring the micrometer; known RBC size | Reliability diagram; expected calibration error (ECE) |

No stage micrometer was available. Instead, the pixel scale of each image is *estimated* from the median diameter of isolated, round segmented cells, assuming a normal RBC is about 7.5 µm. This is clearly a surrogate. The website accepts a real micrometer value when one is available.

The WHO quality-assurance manual [4] describes a reference slide bank that holds confirmed positive slides (all local species) and confirmed negative slides. It also describes monthly blind cross-checking of five weakly positive slides (20–200 parasites/µL) and five negative slides. On top of this, good practice is to check buffer pH before staining and to stain a known positive slide with each new stain batch. We propose using the same slide bank to re-validate the algorithm whenever the camera, stain protocol or software changes. Image QC (step 2) is the digital counterpart of rejecting a poorly made slide.

**Threshold selection.** The model outputs a probability, and a cell is flagged when that probability is at or above a threshold t. The threshold was chosen on validation patients only, as the highest value that still gave at least 95% sensitivity. In screening, a missed infection is a more serious error than an extra review.

### 4.6 Evaluation design
**Reference standard.** The dataset's independent expert labels define the truth; neither the readers nor the model do.
**Patient-level split.** The NIH file names carry a slide or patient code, giving 201 codes: 151 with parasitized cells and 50 without. These were randomly assigned, stratified by infection status, to training (70%), validation (15%) and test (15%) sets, so that **no patient contributes cells to more than one set**. A random split at the cell level would put near-identical cells from the same slide into both training and test sets and inflate the results.
**Human reader study.** A stratified random sample of 200 test cells (100 parasitized, 100 uninfected) was shown one at a time, in random order and without labels, in the website's reader mode, and each decision was timed. The readers were students with brief training, not expert microscopists.
**External test.** The complete whole-field pipeline, including segmentation, was run on the BBBC041 test images. Detected cells were matched to expert boxes (IoU ≥ 0.4), and both segmentation recall and classification performance were measured.
**Metrics.** Table 4 lists the metrics used. 95% confidence intervals use the Wilson method. Because cells from one slide are not independent, a patient-level bootstrap interval is also given. Paired human–algorithm differences are tested with McNemar's exact test, and agreement between readers with Cohen's κ.

**Table 4.** Evaluation metrics (TP = parasitized cell flagged; TN = uninfected cell not flagged; FP = uninfected cell flagged; FN = parasitized cell missed).
| Metric | Formula | Meaning |
|---|---|---|
| Sensitivity (recall) | TP/(TP+FN) | Share of infected cells that are caught |
| Specificity | TN/(TN+FP) | Share of uninfected cells correctly left alone |
| Precision (PPV) | TP/(TP+FP) | When a cell is flagged, how often it is truly infected |
| Accuracy | (TP+TN)/N | Overall agreement; misleading when classes are unbalanced |
| F1-score | 2·Prec·Rec/(Prec+Rec) | Balance of precision and recall |
| False-negative / false-positive rate | FN/(TP+FN); FP/(FP+TN) | Missed infections; unnecessary reviews |
| Time | s per cell | Human: timed by app; algorithm: measured on this laptop's CPU |

---
## 5. Results *(pending: real numbers from evaluate_nih.py, eval_bbbc041.py and the reader study)*
## 6. Discussion *(pending)*
## 7. Limitations *(pending; list ready in methodology)*
## 8. Conclusion *(pending)*

## References (Vancouver, numbered by first citation)
1. World Health Organization. World malaria report 2025. Geneva: WHO; 2025. Available from: https://www.who.int/teams/global-malaria-programme/reports/world-malaria-report-2025
2. World Health Organization. Malaria [fact sheet]. Geneva: WHO. Available from: https://www.who.int/news-room/fact-sheets/detail/malaria
3. Centers for Disease Control and Prevention. DPDx – Malaria [Internet]. Atlanta: CDC; 2024 [reviewed 2024 Dec 13]. Available from: https://www.cdc.gov/dpdx/malaria/index.html
4. World Health Organization. Malaria microscopy quality assurance manual. Version 2. Geneva: WHO; 2016. Available from: https://www.who.int/publications/i/item/9789241549394
5. World Health Organization. Microscopy examination of thick and thin blood films for identification of malaria parasites. Malaria microscopy standard operating procedure MM-SOP-08. Geneva: WHO; 2016. Available from: https://www.who.int/publications/i/item/HTM-GMP-MM-SOP-08
6. Kahama-Maro J, D'Acremont V, Mtasiwa D, Genton B, Lengeler C. Low quality of routine microscopy for malaria at different levels of the health system in Dar es Salaam. Malar J. 2011;10:332. doi:10.1186/1475-2875-10-332
7. O'Meara WP, Barcus M, Wongsrichanalai C, Muth S, Maguire JD, Jordan RG, et al. Reader technique as a source of variability in determining malaria parasite density by microscopy. Malar J. 2006;5:118. doi:10.1186/1475-2875-5-118
8. Poostchi M, Silamut K, Maude RJ, Jaeger S, Thoma G. Image analysis and machine learning for detecting malaria. Transl Res. 2018;194:36-55. doi:10.1016/j.trsl.2017.12.004
9. Rajaraman S, Antani SK, Poostchi M, Silamut K, Hossain MA, Maude RJ, et al. Pre-trained convolutional neural networks as feature extractors toward improved malaria parasite detection in thin blood smear images. PeerJ. 2018;6:e4568. doi:10.7717/peerj.4568
10. World Health Organization. Basic malaria microscopy. Part I: Learner's guide. 2nd ed. Geneva: WHO; 2010. Available from: https://www.who.int/publications/i/item/9241547820
11. World Health Organization. Giemsa staining of malaria blood films. Malaria microscopy standard operating procedure MM-SOP-07A. Geneva: WHO; 2016. Available from: https://www.who.int/publications/i/item/HTM-GMP-MM-SOP-07a
12. Centers for Disease Control and Prevention. DPDx – Blood specimens: staining [Internet]. Atlanta: CDC; 2016 [reviewed 2016 May 3]. Available from: https://www.cdc.gov/dpdx/diagnosticprocedures/blood/staining.html
13. Davidson MW. Resolution [Internet]. Nikon MicroscopyU. Available from: https://www.microscopyu.com/microscopy-basics/resolution
14. Davidson MW. Numerical aperture [Internet]. Nikon MicroscopyU. Available from: https://www.microscopyu.com/microscopy-basics/numerical-aperture
15. Lister Hill National Center for Biomedical Communications. Malaria datasets [Internet]. Bethesda (MD): National Library of Medicine. Available from: https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html
16. Broad Institute. BBBC041v1: P. vivax (malaria) infected human blood smears [Internet]. Broad Bioimage Benchmark Collection. Available from: https://bbbc.broadinstitute.org/BBBC041
17. Ljosa V, Sokolnicki KL, Carpenter AE. Annotated high-throughput microscopy image sets for validation. Nat Methods. 2012;9(7):637. doi:10.1038/nmeth.2083
18. Otsu N. A threshold selection method from gray-level histograms. IEEE Trans Syst Man Cybern. 1979;9(1):62-6. doi:10.1109/TSMC.1979.4310076
19. Zuiderveld K. Contrast limited adaptive histogram equalization. In: Heckbert PS, editor. Graphics gems IV. San Diego: Academic Press; 1994. p. 474-85. doi:10.1016/B978-0-12-336156-1.50061-6
20. Sandler M, Howard A, Zhu M, Zhmoginov A, Chen LC. MobileNetV2: inverted residuals and linear bottlenecks. In: 2018 IEEE/CVF Conference on Computer Vision and Pattern Recognition; 2018. p. 4510-20. doi:10.1109/CVPR.2018.00474
21. Guo C, Pleiss G, Sun Y, Weinberger KQ. On calibration of modern neural networks. In: Proceedings of the 34th International Conference on Machine Learning. PMLR 70; 2017. p. 1321-30. Available from: https://proceedings.mlr.press/v70/guo17a.html
22. He K, Zhang X, Ren S, Sun J. Deep residual learning for image recognition. In: 2016 IEEE Conference on Computer Vision and Pattern Recognition; 2016. p. 770-8. doi:10.1109/CVPR.2016.90
