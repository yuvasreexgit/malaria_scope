<!-- TITLE
course: Analytical Methods and Instrumentation · Final Project Report
title: Malaria on a Blood Smear
subtitle: The Human Eye Versus an Algorithm — an analytical comparison of Giemsa thin-film microscopy and algorithm-assisted image screening
author: Yuvasree
programme: B.Tech Computing and Data Science (Minor: Biological Sciences)
school: School of Computing and Data Science, Sai University
instructor: Course instructor: ____________________
date: November 2026
note: Student research project using public, de-identified image datasets. The software described is a screening and decision-support prototype, not a clinically validated diagnostic device.
-->
## Abstract
Light microscopy of Giemsa-stained blood films is still the reference method for diagnosing malaria in many clinics, but its accuracy depends on the skill, workload and attention of one microscopist. This project designs a complete analytical workflow for thin-film microscopy, from blood collection to interpretation, and builds and evaluates an algorithm-assisted screening method on the same footing. Wet-laboratory stages were described from WHO and CDC protocols. All computational stages were implemented and measured on public, expert-annotated images. The pipeline has five stages: image quality control; colour normalisation, denoising and contrast enhancement; red blood cell segmentation (Otsu thresholding and watershed); a MobileNetV2 convolutional neural network with temperature-scaled probabilities; and mandatory human verification of flagged cells. On 3,633 cells from 29 held-out patients (NIH dataset, patient-level split), the CNN reached a sensitivity of 97.8% (95% CI 97.0–98.4) and a specificity of 92.5% (91.3–93.6), with a ROC-AUC of 0.992, in about 5 ms per cell on a laptop CPU. A colour-threshold rule reached 95% sensitivity only by flagging every cell. On an external dataset (BBBC041, *P. vivax*, different camera), the classifier remained accurate on the cells it received: sensitivity 95.4% and specificity 99.3%. However, segmentation found only 79% of infected cells, so end-to-end sensitivity was 75%. Quality-control thresholds calibrated on one camera had to be recalibrated for another. On the same 200 blinded cells, a single untrained human reader reached 77% sensitivity and 44% specificity, against 97% and 96% for the CNN. This mainly reflects over-calling by a novice, not expert performance. We conclude that the algorithm is fast and consistent on images like its training data. However, its performance depends on acquisition and staining conditions, and its precision falls sharply at realistic infection rates. It should therefore be used as a screening aid that prioritises cells for a microscopist, not as a replacement.

## 1. Introduction and background
Malaria remains one of the most important infectious diseases in the world. WHO estimates about 282 million cases and 610,000 deaths in 2024. The WHO African Region carried about 94% of cases and 95% of deaths, and three quarters of the deaths in that region were in children under five [1,2]. The disease is caused by protozoan parasites of the genus *Plasmodium*, transmitted by infected female *Anopheles* mosquitoes. Five species regularly infect humans: *P. falciparum*, *P. vivax*, *P. ovale*, *P. malariae* and *P. knowlesi* [3]. After a stage in the liver, the parasites invade red blood cells (RBCs) and pass through ring, trophozoite and schizont stages before the cell bursts. Some parasites develop into gametocytes, the form taken up by mosquitoes [3]. Because the parasite lives *inside* the red cell, it can be seen directly on a stained blood film.

WHO recommends that every suspected case be confirmed by a parasite-based test, either microscopy or a rapid diagnostic test, before treatment [2,4]. Microscopy is still described as the "gold standard" [3]. It is cheap per slide, identifies the species and allows the parasite density to be estimated. Its weakness is its dependence on the reader. In health facilities in Dar es Salaam, routine laboratories reported 53% of slides as positive when expert re-reading found only 2%, a routine specificity of just 47.3% [5]. Parasite counts also vary with reader technique [6]. Low densities are easily missed: WHO estimates a 34.8% chance of a false-negative result when there is on average one parasite per 100 fields [4].

Digital image analysis, with a camera or a smartphone on the eyepiece, has been proposed to support microscopists [7]. CNNs trained on expert-labelled cells report high accuracy on public data [8]. That raises analytical questions: how the reference standard was defined, whether training and test patients overlapped, and whether the model works on another clinic's images. This project treats the algorithm as an analytical method that must be calibrated, quality-controlled and validated like any other.

## 2. Problem statement and objectives
A rural clinic relies on one trained microscopist, and a start-up proposes software that screens digital images of the same smears. The question is **how the two methods compare on the same expert-labelled images, what each gets wrong, and under what controls the software could be trusted as a screening aid.** The objectives were:

1. Describe the complete analytical workflow, from blood collection and Giemsa staining to bright-field microscopy and interpretation.
2. Explain the instrumentation, and the calibration and quality-control steps on which a reliable result depends.
3. Implement an image-analysis pipeline (quality control, preprocessing, segmentation, CNN classification, human verification) on public, de-identified, expert-annotated images.
4. Evaluate it honestly on held-out patients and on an independent external dataset, and set out a fair human-versus-algorithm comparison on identical images.
5. Interpret the results in terms of screening risk and state the limitations clearly.

*Scope.* No laboratory work was done. Stages A–D of the workflow (Figure 2) are described from WHO and CDC protocols, and all computational stages were implemented and measured on a laptop.

## 3. Scientific principle of Giemsa-stained thin-film microscopy
**Giemsa staining.** Giemsa is a Romanowsky-type stain. Its basic dyes (methylene blue and azure B) bind acidic structures such as DNA and RNA, and its acidic dye (eosin) binds basic structures such as haemoglobin [9]. In a good film, parasite chromatin is red-purple, parasite cytoplasm is blue, and RBCs are pale pink to grey. A young ring form therefore looks like a small blue ring with a dark-red dot inside a pink cell. WHO specifies stain diluted in buffered water at pH 7.2, which best shows the stippling needed for species identification [10]. A wrong pH shifts the film towards red or blue, and old or unfiltered stain leaves precipitate that mimics parasites, so stain chemistry is a real source of analytical error for both methods.

**Thin versus thick films.** A thick film is a concentrated, unfixed drop in which RBCs lyse during staining. Much more blood is searched per field, so it is the more sensitive film for detection. A thin film is a single layer of cells fixed in methanol, so the RBCs stay intact [10,11]. The parasite can then be seen *inside* its host cell, together with changes such as cell enlargement or Schüffner's dots that help identify the species. Thin films are also what cell-level image analysis needs. This project analyses thin films, while recognising that clinical practice uses both kinds.

**What the microscopist looks for.** At the feathered edge, where cells lie in one layer, the reader scans field by field with the 100× oil objective. They look for rings, trophozoites, schizonts and gametocytes inside RBCs. They must reject lookalikes such as platelets lying over cells, stain precipitate, Howell–Jolly bodies and dirt [9]. At least 100 high-power fields of a thick film must be examined before reporting "no malaria parasites seen" [12], which is why careful microscopy is slow.

## 4. Materials, instruments and methods
### 4.1 Sample collection and slide preparation (described protocol)
Peripheral blood is collected by finger-prick, or into EDTA by venepuncture when it cannot be smeared at once. Standard biosafety precautions apply: gloves, sharps disposal, surface disinfection, and slides labelled with a code rather than a name [9]. A small drop is spread with a second slide into a thin film with a feathered edge, and left to air-dry. The film is fixed in absolute methanol (about a 2-second dip) and then stained with Giemsa in pH 7.2 buffer (Table 1). The slide is rinsed gently with buffered water and dried vertically before oil is applied [10,11].

**Table 1.** Giemsa staining conditions for malaria blood films recommended by WHO and CDC.
| Method | WHO MM-SOP-07A [10] | CDC DPDx [11] | Typical use |
|---|---|---|---|
| Slow | 3% Giemsa, 45–60 min | 2.5% Giemsa, 45–60 min | Batches; cleaner staining |
| Rapid | 10% Giemsa, 8–10 min | 10% Giemsa, 10 min | Single urgent slides |
| Buffer / fixation | pH 7.2; thin film fixed in methanol | pH 7.2; thin film fixed in methanol | Thick films are not fixed |

### 4.2 Instrumentation: the bright-field compound microscope
Figure 1 shows the light path. Light from an LED or halogen source passes through the collector and field diaphragm. The condenser focuses it onto the specimen, and the aperture (iris) diaphragm sets the cone angle, trading resolution against contrast. The objective collects the transmitted light, and the eyepiece, or a camera on the trinocular port, forms the final image. A 100× objective with a 10× eyepiece gives 1000× total magnification.

Magnification alone does not reveal detail. What matters is resolution, r = λ/(2·NA), where λ is the wavelength and NA the numerical aperture of the objective [13]. With green light (λ ≈ 550 nm) and a 100× oil objective of NA 1.25, r ≈ 0.22 µm. A dry 40× objective (NA 0.65) gives about 0.42 µm, which is too coarse to resolve a ring-form chromatin dot inside a 7–8 µm RBC reliably. An NA above 1 is only possible because immersion oil (refractive index about 1.5, the same as glass) fills the gap between slide and lens. Without oil, light would be refracted away at the glass–air surface. Practical oil objectives reach an NA of about 1.4 [14]. This is why malaria films are read at about 1000× under oil. Further magnification only enlarges the blur ("empty magnification").

FIGURE: results/figures/fig_microscope.png | 8 | **Figure 1.** Labelled schematic of a bright-field compound microscope set up for oil-immersion examination of a thin film, showing the light path (yellow) and the camera port used for digital acquisition (drawn for this project).

### 4.3 Digital acquisition and datasets
For digital analysis, a trinocular camera or a phone with an eyepiece adapter captures fields at 100× oil. Exposure, white balance and gain are locked for a session, and images are saved losslessly under a coded identifier. Two public, de-identified datasets were used (Table 2). The NIH file names contain a slide or patient code, giving 201 codes: 151 with parasitized cells and 50 without, which matches the 150 infected and 50 healthy patients reported by the authors [8].

**Table 2.** Public image datasets used in this study.
| | NIH/NLM malaria cell images [8,15] | BBBC041v1 [16,17] |
|---|---|---|
| Content | 27,558 single-RBC crops (13,779 parasitized, 13,779 uninfected) | Whole fields with expert boxes; test split: 120 fields, 5,614 uninfected RBCs, 303 infected cells |
| Source | *P. falciparum* patients and healthy donors, Chittagong, Bangladesh; smartphone on microscope | *P. vivax*; ring, trophozoite, schizont, gametocyte classes; different camera |
| Reference labels | Expert slide reader, Mahidol–Oxford Tropical Medicine Research Unit | Expert-annotated bounding boxes |
| Use here | Training (141 patients), validation (31), test (29); human reading set | External test of the whole-field pipeline |
| Licence | Public; no dataset-specific licence stated | CC BY-NC-SA 3.0 |

### 4.4 Algorithm design
The pipeline is summarised in Figure 2 and has ten steps.

- **Image quality assessment.** Four checks return pass, warn or fail before any interpretation: sharpness (variance of the Laplacian), clipped pixels inside cells, background brightness and background colour cast. On 60 sharp BBBC041 training fields the focus measure had a median of 58. After a mild blur (σ = 2 px) the median fell to 8, and 92% of blurred fields failed (threshold 15), while no sharp field did.
- **Preprocessing.** The colour channels are scaled so that the brightest 20% of pixels (background plasma) become neutral, which is the digital equivalent of white-balancing on a blank field.
- **Noise reduction.** A small bilateral filter smooths noise but keeps edges, so tiny chromatin dots survive.
- **Contrast enhancement.** CLAHE [19] is applied to the lightness channel of CIELAB only, so Giemsa hues are not shifted.
- **RBC segmentation.** Stained cells absorb green light, so (255 − green) separates cells from background, and Otsu's method [18] picks the threshold. Holes left by central pallor are filled, and touching cells are split with a distance transform and watershed. Objects smaller than 0.3× or larger than 3× the area of a typical RBC are rejected. The pixel scale used for this filter is estimated from the median diameter of isolated round cells.
- **Candidate detection.** Pixels darker and more magenta than the cell's own average are marked as "chromatin-like". The two parameters were tuned on validation patients. This score is shown only to prioritise and explain, never to decide.
- **Classification.** MobileNetV2 [20], pretrained on ImageNet, was fine-tuned on 96 × 96-pixel crops from the 19,758 training cells. Augmentation used random 90° rotations, flips, and small brightness and colour-gain changes to imitate stain and camera variation. Training ran on a 4-thread laptop CPU. An earlier eight-epoch run (interrupted) showed validation AUC levelling off at 0.988–0.992, so one epoch of fine-tuning (validation AUC 0.990) was used. Two baselines were compared: 27 hand-crafted colour/texture features with logistic regression, and the colour rule alone.
- **Output and human verification.** Flagged cells are shown with their probability and a triage message ("priority review" or "no cells flagged, routine review still required"), never "positive" or "negative". The microscopist confirms or rejects each flag, and the human decision is the result of record.

Steps 1–7 are a simple image-processing prototype that cannot diagnose malaria. Step 8 is a trained model with measured performance, but it is not a validated diagnostic device.

FIGURE: results/figures/fig_workflow.png | 13 | **Figure 2.** End-to-end analytical workflow: wet laboratory and instrumentation (A–C), human arm (D), digital and algorithm arm (E–F), and common evaluation against the same expert labels (G–H).

### 4.5 Calibration and quality assurance
"Calibration" has two unrelated meanings in this project (Table 3). Optical calibration fixes the length scale. Without a stage micrometer, the pixel scale of each image was *estimated* from the median diameter of isolated round cells, assuming a normal RBC is about 7.5 µm. This is a clearly labelled surrogate, and the website accepts a measured micrometer value instead. Probability calibration was done by fitting a temperature T = 1.37 on validation logits. The flagging threshold (p ≥ 0.30) was fixed on validation patients as the highest value still giving ≥95% sensitivity, because a missed infection is worse than an extra review.

**Table 3.** Optical calibration and model probability calibration compared.
| | Optical / metrological calibration | Model probability calibration |
|---|---|---|
| What | µm per eyepiece-graticule division; µm per image pixel | Agreement between predicted probability and observed frequency |
| How | Image a stage micrometer with the same objective, camera and zoom | Temperature scaling, p = σ(z/T), fitted on validation patients [21] |
| Why | Size filters and measurements in physical units transfer between cameras | A probability of 0.8 should mean about 80% of such cells are infected |
| Checked by | Re-measuring the micrometer; known RBC size | Reliability diagram; expected calibration error (ECE) |

On the human side, the WHO quality-assurance manual describes a reference slide bank of confirmed positive slides (all local species) and confirmed negative slides. It also describes monthly blind cross-checking of five weakly positive and five negative slides [4]. Good practice adds a pH check of the buffer and a known positive slide with each new stain batch. We propose using the same slide bank to re-validate the algorithm whenever the camera, staining protocol or software changes. Automated image quality control is the digital counterpart of rejecting a badly made slide.

### 4.6 Evaluation design and metrics
The dataset's independent expert labels were the reference standard. Patients, not cells, were randomly assigned (stratified by infection status) to training, validation and test sets, so no patient contributed cells to more than one set. A cell-level split would put near-identical cells from one slide on both sides and inflate the score. Thresholds and the temperature were fixed before the test set was opened. For the human arm, the website contains a blinded, timed reader mode that shows a stratified random sample of 200 test cells (100 parasitized, 100 uninfected) in random order, so that human and algorithm can be scored on identical cells. External validity was tested by running the whole-field pipeline on the BBBC041 test fields: detections were matched to expert boxes at an intersection-over-union of at least 0.4. The metrics are defined in Table 4. 95% confidence intervals use the Wilson method, plus a patient-level bootstrap because cells from one slide are not independent.

**Table 4.** Evaluation metrics (TP: parasitized cell flagged; TN: uninfected cell not flagged; FP: uninfected cell flagged; FN: parasitized cell missed).
| Metric | Formula | Plain meaning |
|---|---|---|
| Sensitivity (recall) | TP/(TP+FN) | Share of infected cells that are caught |
| Specificity | TN/(TN+FP) | Share of uninfected cells correctly left alone |
| Precision (PPV) | TP/(TP+FP) | When a cell is flagged, how often it is truly infected |
| Accuracy | (TP+TN)/N | Overall agreement; misleading when classes are unbalanced |
| F1-score | 2·Precision·Recall/(Precision+Recall) | Balance of precision and recall |
| FN rate / FP rate | FN/(TP+FN); FP/(FP+TN) | Missed infections / unnecessary reviews |
| Time | seconds per cell or per field | Human: timed by the app; algorithm: laptop CPU |

## 5. Results
### 5.1 Internal test: held-out patients
Table 5 gives the performance on 3,633 cells from the 29 test patients, at thresholds fixed on validation. At the screening threshold the CNN missed 36 of 1,647 parasitized cells (sensitivity 97.8%) and flagged 149 of 1,986 uninfected cells (specificity 92.5%). Resampling whole patients gave wider but similar intervals (sensitivity 96.3–98.6%, specificity 89.4–95.1%). Inference took about 5 ms per cell on the laptop CPU, so a 50-cell field is scored in well under a second. Figure 3 shows the ROC and precision–recall curves.

**Table 5.** Internal test results on NIH test patients (3,633 cells; thresholds chosen on validation patients only). Screening = ≥95% validation sensitivity; balanced = Youden index.
| Method | Threshold | Sensitivity (95% CI) | Specificity (95% CI) | Precision | F1 | ROC-AUC |
|---|---|---|---|---|---|---|
| CNN (MobileNetV2), screening | 0.30 | 97.8% (97.0–98.4) | 92.5% (91.3–93.6) | 91.5% | 0.946 | 0.992 |
| Feature baseline + logistic regression, screening | 0.08 | 99.0% (98.4–99.4) | 68.3% (66.2–70.3) | 72.2% | 0.835 | 0.975 |
| Feature baseline, balanced | 0.33 | 95.7% (94.6–96.6) | 92.4% (91.1–93.4) | 91.2% | 0.934 | 0.975 |
| Colour rule, screening | 0.000 | 100% | 0.0% | 45.3% | 0.624 | 0.951 |
| Colour rule, balanced | 0.003 | 90.3% (88.8–91.6) | 94.7% (93.6–95.6) | 93.4% | 0.918 | 0.951 |

FIGURE: results/figures/fig_roc_pr.png | 12 | **Figure 3.** ROC (left) and precision–recall (right) curves on the NIH test patients for the CNN, the hand-crafted feature baseline and the colour rule.

Three observations stand out. First, the CNN was the only method that kept specificity above 90% while meeting the screening target. The feature baseline needed a very low threshold to reach 95% sensitivity, and its specificity dropped to 68%. Second, the colour rule could not reach the screening target at all. More than 5% of expert-labelled parasitized cells contained no pixel the rule considered chromatin-like, so 95% sensitivity required flagging every cell. Third, probability calibration did not transfer perfectly. Temperature scaling fitted on validation patients changed the test expected calibration error from 0.014 to 0.026, so the model's probabilities should be read as a ranking score rather than an exact risk.

Figure 4 shows typical errors. Several "false positives" contain a clear purple inclusion, and some "false negatives" show no visible parasite. Without the original slides we cannot tell whether these are reference-label errors or true lookalikes. Either way, it shows that the reference standard itself is a source of uncertainty.

FIGURE: results/figures/fig_examples.png | 9.5 | **Figure 4.** Example test-cell decisions by the CNN at the screening threshold (p = calibrated probability). Rows: true positives, missed parasitized cells, uninfected cells flagged, correctly cleared cells.

### 5.2 External test: a different dataset
The complete pipeline was run on the 120 BBBC041 test fields. These differ from the training data in species (*P. vivax*), site, camera (1944 × 1383 px) and colour (Figure 5). The first run exposed two failures. **Image QC rejected all 120 fields as out of focus.** The fields were sharp but low-contrast, and the raw Laplacian variance scales with contrast, so a threshold set on one camera rejected every image from another. **In 14 fields, segmentation largely failed** (under 30% of cells found), because small round specks of debris were taken as the "typical" cell size. Both faults were corrected: the grey image is now contrast-stretched before the sharpness measure (recalibrated on *training* fields only), and specks are excluded from the size estimate. The test was then re-run. Because these fixes were prompted by the test set, the re-run is reported as a **post-hoc** result that would need fresh data to confirm. In the re-run, 119 of 120 fields passed QC (one warning).

**Table 6.** External test of the whole-field pipeline on BBBC041 (120 fields; after the post-hoc QC and size-estimate fixes; thresholds unchanged from NIH validation).
| Measure | Result |
|---|---|
| RBCs found by segmentation | 4,511 of 5,917 expert-annotated cells (recall 76.2%); 91.5% of detections matched an expert box |
| Infected cells reaching the classifier | 239 of 303 (78.9%) |
| CNN on matched cells, screening threshold | Sensitivity 95.4% (91.9–97.4); specificity 99.3% (99.0–99.5); precision 88.0%; ROC-AUC 0.997 |
| By stage (sensitivity) | Ring 96.1% (n = 154); trophozoite 94.0% (n = 67); gametocyte 9/10; schizont 8/8 |
| End-to-end (all 303 infected cells) | 228 flagged (75.2%) |
| Colour rule, same cells | ROC-AUC 0.964; at its NIH balanced threshold, sensitivity 99.2%, specificity 55.5%, precision 11.1% |
| Field level | 90.4% of 115 fields with parasites received ≥1 flag; 3 of 5 parasite-free fields also received a flag |
| Time | Median 3.8 s per field (QC, preprocessing, segmentation, classification) on the laptop CPU |

FIGURE: results/figures/fig_external.png | 12.5 | **Figure 5.** External test on BBBC041. Left: ROC curves of the CNN and the colour rule on segmented cells. Right: CNN sensitivity and specificity on the internal NIH test and the external BBBC041 test at the same, unchanged threshold.

Two results stand out. First, the classifier transferred well. On the cells it received, its sensitivity was similar to the internal test and its specificity was higher, probably because *P. vivax* rings and trophozoites are large and clearly stained in these images. Second, the colour rule did not transfer. At the threshold chosen on NIH data it flagged 44% of uninfected cells, so only one flag in nine was correct. The **weakest link was segmentation**, not classification. About a quarter of infected cells, often overlapping cells or cells at the image edge, never reached the classifier, which limited end-to-end sensitivity to 75%.

### 5.3 Effect of image quality
To link algorithm performance to the acquisition variables discussed in Section 4, each NIH test cell was degraded in a controlled way and re-scored at the unchanged threshold (Figure 6).

- **Blur** (σ = 3 px) kept the AUC at 0.985 but lowered specificity from 92.5% to 88.7%, because blurred uninfected cells were more often flagged.
- **JPEG compression** made little difference down to quality 30. At quality 8, specificity fell to 64.9%, as compression blocks were mistaken for inclusions.
- **Exposure changes** of ±40% and **stain-colour shifts** (Δb* = ±20) changed sensitivity and specificity by less than 2–4 points. This reflects the colour augmentation used in training.
- **Sensor noise** was the most damaging. At an SD of 20 grey levels, sensitivity fell to 77.4%, and at 30 to 49.2%, because noise hides the small chromatin dot.

FIGURE: results/figures/fig_robustness.png | 16 | **Figure 6.** Sensitivity and specificity of the CNN on NIH test cells under controlled degradation (fixed validation threshold). Image-quality problems mainly cause missed parasites (noise) or extra false alarms (blur, heavy compression).

Noise and heavy compression are exactly what low light, high camera gain or poor storage produce. This supports the use of locked camera settings, lossless storage and an image-QC gate.

### 5.4 Human versus algorithm
One reader (R1, the author; a non-expert with brief training from the reader sheet) classified all 200 blinded test cells in the website's reader mode. The CNN's decisions on the same cells had been fixed before the session (Table 7).

**Table 7.** Human reader versus CNN on the same 200 blinded NIH test cells (100 parasitized, 100 uninfected). 95% Wilson CIs in brackets.
| | Sensitivity | Specificity | Precision | Median time per cell |
|---|---|---|---|---|
| CNN (screening threshold) | 97.0% (91.5–99.0) | 96.0% (90.2–98.4) | 96.0% | 0.005 s |
| Reader R1, "unsure" counted as flagged (n = 22) | 77.0% (67.8–84.2) | 44.0% (34.7–53.8) | 57.9% | 0.87 s (IQR 0.44–1.66) |
| Reader R1, decided answers only (n = 178) | 74.4% | 50.0% | 60.4% | — |

The reader caught about three quarters of parasitized cells, but the larger problem was **over-calling**: 56 of 100 uninfected cells were flagged or marked unsure. The CNN was correct on 74 cells the reader got wrong, and the reader was correct on 2 cells the CNN got wrong (exact McNemar test, p < 0.001). Ten of the 22 "unsure" cells were truly parasitized, so the reader often recognised a difficult cell without being able to resolve it. These results must be read narrowly. They come from one untrained reader making fast decisions (a quarter in under 0.44 s), looking at isolated cell crops with no neighbouring cells, no focus adjustment and no species context. They show how hard the task is without training, not how an expert microscopist would perform, and inter-observer variability (κ) could not be estimated with a single reader. For context only, published field data show what routine human performance can look like. In Dar es Salaam, routine slide-level microscopy had a sensitivity of 71.4% and a specificity of 47.3% against expert re-reading [5]. These figures come from a different task and setting, so they cannot be compared numerically with our cell-level results. It is notable, though, that our untrained reader showed the same error pattern as those routine laboratories: frequent over-calling and low specificity. The algorithm was also about 170 times faster per cell. Its value, however, lies in ordering cells for review, not in replacing the review.

### 5.5 What the numbers mean in a real smear (illustrative calculation)
The test set is about 45% parasitized, but in a real smear most cells are uninfected. Applying Bayes' rule to the measured sensitivity and specificity (an illustrative calculation, not a measurement), the expected precision of a flag is 92.9% when half of the cells are infected. It falls to 59.2% at 10%, 21.0% at 2% and 6.1% at 0.5%. At low parasite densities most flags would therefore be false alarms. This is not a reason to reject the tool. It is the reason flags must go to a human rather than be reported as a result.

## 6. Discussion
On images from the same population it was trained on, the algorithm did what a screening aid should do: it caught almost all parasitized cells, cleared over 90% of uninfected ones, gave the same answer every time, and took milliseconds. The comparison with the two baselines answers the scenario's central question about simple image processing. A colour threshold captures part of the signal (AUC 0.95), but it cannot be pushed to screening sensitivity without flagging everything. The reason is that some parasites are faint and many non-parasite structures are purple. A learned model separates these cases far better, which justifies the extra complexity.

The analytical lesson is that performance is a property of the whole system, not of the model alone. The classifier itself transferred to a new species and camera better than expected. The full pipeline did not perform as well, because segmentation lost a quarter of infected cells, and a sharpness check calibrated on one camera rejected every image from another. In other words, the failures happened at the "instrument" stages (acquisition, quality control and segmentation), not in the "intelligent" step. The robustness experiment ties this to the instrument: focus, exposure and stain colour, the same variables a microscopist controls with the fine-focus knob, the condenser and the buffer pH, directly change sensitivity and specificity. This is why image quality control, locked acquisition settings, stain quality control and a reference slide bank belong in the algorithm's workflow just as much as in the human one.

How does this compare with the microscopist? The algorithm's strengths are consistency, speed and tirelessness, which address the fatigue and workload problems behind poor routine microscopy [5,6]. The human's strengths are context, species recognition, rejection of unfamiliar artefacts and accountability. Because they make different errors, the best design combines them: the algorithm prioritises, the human confirms. Accuracy alone is a poor summary, since the same model would mostly raise false alarms at clinic-level infection rates (Section 5.5).

## 7. Limitations
- **No laboratory data.** The wet-lab stages were described, not performed, and the pixel scale is a surrogate estimate rather than a stage-micrometer calibration.
- **Single-source training data.** One hospital, one camera type, one annotator, and mostly *P. falciparum*. Generalisation to other species, stains and cameras is limited, as the external test shows.
- **Cell-level, balanced test sets.** Real slides have far lower infection rates, and thin films are less sensitive than thick films for low-density infections. A patient-level diagnosis would also need many fields per slide.
- **Imperfect reference standard.** Some labels appear questionable (Figure 4), and no PCR confirmation was available.
- **Staining and image quality.** Poor staining, precipitate and blur degrade performance, and artefacts can be mistaken for parasites by both methods.
- **Human arm.** Only one non-expert reader completed the study, working on single-cell crops. This does not represent an expert microscopist examining a whole slide under oil, and inter-observer variability (κ) could not be measured.
- **Short training and partial calibration.** The model was fine-tuned briefly on a CPU, and temperature scaling did not improve calibration on test patients.
- **Validation still needed.** Independent prospective clinical validation at the intended sites, against expert microscopy and PCR, would be required before any clinical use.

## 8. Conclusion
A complete analytical workflow for malaria thin-film microscopy was set out, from sample collection, Giemsa staining and oil-immersion microscopy to digital acquisition, image analysis, calibration, quality control and evaluation. An algorithm-assisted screening pipeline was built and tested honestly: patient-level splits, thresholds fixed in advance, confidence intervals, an external dataset and robustness checks. On images like its training data, the CNN screened cells with high sensitivity and specificity in milliseconds. A simple colour rule could not match it, and performance depended on image quality and data source. The algorithm is therefore best used as a decision-support tool that prioritises suspicious cells for a trained microscopist, with calibration and quality control applied to both. Future work should add thick-film analysis, stain normalisation, multi-site and multi-species training data, slide-level parasite density estimation, and a prospective study against expert microscopy and PCR.

## References
REF 1. World Health Organization. World malaria report 2025. Geneva: WHO; 2025. Available from: https://www.who.int/teams/global-malaria-programme/reports/world-malaria-report-2025
REF 2. World Health Organization. Malaria [fact sheet]. Geneva: WHO. Available from: https://www.who.int/news-room/fact-sheets/detail/malaria
REF 3. Centers for Disease Control and Prevention. DPDx – Malaria [Internet]. Atlanta: CDC; 2024 [reviewed 2024 Dec 13]. Available from: https://www.cdc.gov/dpdx/malaria/index.html
REF 4. World Health Organization. Malaria microscopy quality assurance manual. Version 2. Geneva: WHO; 2016. Available from: https://www.who.int/publications/i/item/9789241549394
REF 5. Kahama-Maro J, D'Acremont V, Mtasiwa D, Genton B, Lengeler C. Low quality of routine microscopy for malaria at different levels of the health system in Dar es Salaam. Malar J. 2011;10:332. doi:10.1186/1475-2875-10-332
REF 6. O'Meara WP, Barcus M, Wongsrichanalai C, Muth S, Maguire JD, Jordan RG, et al. Reader technique as a source of variability in determining malaria parasite density by microscopy. Malar J. 2006;5:118. doi:10.1186/1475-2875-5-118
REF 7. Poostchi M, Silamut K, Maude RJ, Jaeger S, Thoma G. Image analysis and machine learning for detecting malaria. Transl Res. 2018;194:36-55. doi:10.1016/j.trsl.2017.12.004
REF 8. Rajaraman S, Antani SK, Poostchi M, Silamut K, Hossain MA, Maude RJ, et al. Pre-trained convolutional neural networks as feature extractors toward improved malaria parasite detection in thin blood smear images. PeerJ. 2018;6:e4568. doi:10.7717/peerj.4568
REF 9. World Health Organization. Basic malaria microscopy. Part I: Learner's guide. 2nd ed. Geneva: WHO; 2010. Available from: https://www.who.int/publications/i/item/9241547820
REF 10. World Health Organization. Giemsa staining of malaria blood films. Malaria microscopy standard operating procedure MM-SOP-07A. Geneva: WHO; 2016. Available from: https://www.who.int/publications/i/item/HTM-GMP-MM-SOP-07a
REF 11. Centers for Disease Control and Prevention. DPDx – Blood specimens: staining [Internet]. Atlanta: CDC; 2016 [reviewed 2016 May 3]. Available from: https://www.cdc.gov/dpdx/diagnosticprocedures/blood/staining.html
REF 12. World Health Organization. Microscopy examination of thick and thin blood films for identification of malaria parasites. Malaria microscopy standard operating procedure MM-SOP-08. Geneva: WHO; 2016. Available from: https://www.who.int/publications/i/item/HTM-GMP-MM-SOP-08
REF 13. Davidson MW. Resolution [Internet]. Nikon MicroscopyU. Available from: https://www.microscopyu.com/microscopy-basics/resolution
REF 14. Davidson MW. Numerical aperture [Internet]. Nikon MicroscopyU. Available from: https://www.microscopyu.com/microscopy-basics/numerical-aperture
REF 15. Lister Hill National Center for Biomedical Communications. Malaria datasets [Internet]. Bethesda (MD): National Library of Medicine. Available from: https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html
REF 16. Broad Institute. BBBC041v1: P. vivax (malaria) infected human blood smears [Internet]. Broad Bioimage Benchmark Collection. Available from: https://bbbc.broadinstitute.org/BBBC041
REF 17. Ljosa V, Sokolnicki KL, Carpenter AE. Annotated high-throughput microscopy image sets for validation. Nat Methods. 2012;9(7):637. doi:10.1038/nmeth.2083
REF 18. Otsu N. A threshold selection method from gray-level histograms. IEEE Trans Syst Man Cybern. 1979;9(1):62-6. doi:10.1109/TSMC.1979.4310076
REF 19. Zuiderveld K. Contrast limited adaptive histogram equalization. In: Heckbert PS, editor. Graphics gems IV. San Diego: Academic Press; 1994. p. 474-85. doi:10.1016/B978-0-12-336156-1.50061-6
REF 20. Sandler M, Howard A, Zhu M, Zhmoginov A, Chen LC. MobileNetV2: inverted residuals and linear bottlenecks. In: 2018 IEEE/CVF Conference on Computer Vision and Pattern Recognition; 2018. p. 4510-20. doi:10.1109/CVPR.2018.00474
REF 21. Guo C, Pleiss G, Sun Y, Weinberger KQ. On calibration of modern neural networks. In: Proceedings of the 34th International Conference on Machine Learning. PMLR 70; 2017. p. 1321-30. Available from: https://proceedings.mlr.press/v70/guo17a.html
