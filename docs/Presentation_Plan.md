# MalariaScope — Presentation plan and speaking notes
10 slides · ~10 minutes · then 3 minutes of questions. Same terms, figures and numbers as the report and website.

---

## Slide 1 — Malaria on a Blood Smear: The Human Eye Versus an Algorithm  (≈45 s)
**On the slide:** Title, subtitle "An analytical comparison of Giemsa thin-film microscopy and algorithm-assisted screening", your name, course, date. One clean microscopy field image (BBBC041 sample, credited) as the background on one side.
**Say:**
"Good morning. Malaria is still diagnosed in many clinics by a person looking down a microscope at a stained drop of blood. My project asks a simple question: if we give the same images to a trained eye and to an algorithm, how do they compare, and what has to be controlled before we can trust the algorithm? I treated this as an analytical method, not just a coding exercise."

## Slide 2 — Why manual microscopy is hard  (≈60 s)
**On the slide:** 3 icons/numbers:
- **282 million** cases, **610,000** deaths (2024) [WHO 2025]
- Routine labs called **53%** of slides positive; experts found **2%** [Kahama-Maro 2011]
- **34.8%** chance of missing a very low-density infection (1 parasite / 100 fields) [WHO QA manual]
**Say:**
"Microscopy is cheap and shows the species, which is why WHO still uses it. But it depends on the person. In a Tanzanian study, routine labs over-called malaria massively. And when parasites are scarce, even a careful reader misses them about a third of the time. Fatigue and workload make it worse in a rural clinic with one microscopist."

## Slide 3 — Scientific principle: Giemsa thin films  (≈60 s)
**On the slide:** Left: a stained field (sample). Right: 3 short labels — "Chromatin → red-purple dot", "Cytoplasm → blue", "RBC → pale pink". Bottom strip: Thin film = methanol-fixed, RBCs intact, species ID · Thick film = lysed, more sensitive. "Giemsa in buffer pH 7.2".
**Say:**
"Giemsa is a Romanowsky stain. Its basic dyes bind DNA and RNA and turn the parasite's nucleus purple-red; eosin turns haemoglobin pink. So a young parasite looks like a blue ring with a red dot inside a pink cell. The pH must be 7.2, otherwise colours shift, which matters for both the human and the algorithm. We use thin films because the cells stay intact after methanol fixation, so each cell can be checked individually."

## Slide 4 — Instrumentation: bright-field microscope  (≈70 s)
**On the slide:** Figure: labelled microscope schematic (fig_microscope.png). Callout: 100× oil × 10× eyepiece = 1000×; r = λ/(2NA) ≈ 0.22 µm.
**Say:**
"Light goes from the lamp through the condenser and iris diaphragm, through the slide, into the objective and up to the eyepiece or the camera. The key is not magnification but resolution. Resolution is wavelength divided by twice the numerical aperture. With oil, the 100× objective reaches NA around 1.25 to 1.4, so it can separate details about 0.2 µm apart, small enough for a chromatin dot inside a 7–8 µm red cell. Oil works because it has the same refractive index as glass, so light isn't bent away."

## Slide 5 — The analytical workflow  (≈60 s)
**On the slide:** Figure: fig_workflow.png. Highlight "same expert-labelled test images" box.
**Say:**
"Here is the full workflow. The wet-lab part — collection, smear, fixation, staining, microscopy — is the same for both methods. Then it splits: the human reads the slide, or the camera captures it and the algorithm analyses it. Both are judged against the same expert reference labels. I did not have lab access, so the wet-lab stages are described from WHO and CDC protocols, and the images come from public expert-labelled datasets."

## Slide 6 — The algorithm  (≈70 s)
**On the slide:** Figure: fig_algorithm.png. Below: a single demo screenshot (overlay with flagged boxes) from the website.
**Say:**
"First the image must pass a quality check — focus, exposure, illumination. Then I neutralise the background colour, reduce noise and enhance contrast. Red cells are found with Otsu's threshold and watershed to split touching cells. A colour rule finds purple spots, but only to prioritise, because platelets and stain debris are purple too. The decision comes from a CNN, MobileNetV2, trained on about twenty thousand expert-labelled cells. Finally — and this is important — flagged cells go to a human, who confirms or rejects them."

## Slide 7 — Calibration and quality control  (≈60 s)
**On the slide:** Two-column table: "Optical calibration (stage micrometer → µm/pixel)" vs "Model probability calibration (temperature scaling → reliability diagram)". Small reliability diagram figure. Bullets: reference slide bank, blind cross-checking, threshold chosen on validation for ≥95% sensitivity.
**Say:**
"Calibration means two different things here. Optical calibration uses a stage micrometer so measurements are in micrometres. Probability calibration makes the model's 0.8 actually mean 80%. I fitted a temperature on validation patients and checked it with a reliability diagram. The flagging threshold was fixed before testing, aimed at 95% sensitivity, because missing an infection is worse than an extra review."

## Slide 8 — Human vs algorithm: results  (≈90 s)
**On the slide:** Metric table (CNN, feature baseline, colour rule, external, 200-cell set: CNN vs human R1); human-vs-CNN bar chart with time per cell; prevalence box.
**Say:**
"These are real results on 3,633 cells from 29 patients the model never saw. The CNN caught 97.8% of parasitized cells and cleared 92.5% of uninfected ones, in about 5 milliseconds per cell. A colour rule could only reach 95% sensitivity by flagging every cell. On a completely different dataset — P. vivax, another camera — the classifier still had 95.4% sensitivity on the cells it received, but segmentation missed about a quarter of infected cells, so end-to-end sensitivity was 75%. For the human arm, I read the same 200 blinded test cells myself. I caught 77% of parasitized cells but flagged 56 of 100 uninfected cells, so my specificity was only 44%; the CNN got 97% and 96%. My main error was over-calling — the same pattern as the routine labs in Tanzania. But I'm an untrained reader clicking fast on isolated crops, so this is not expert-microscopist performance. Finally, at 2% infected cells only about 21% of flags would be real, which is why every flag goes to a human."

## Slide 9 — Limitations, reliability, clinical considerations  (≈60 s)
**On the slide:** 6 short bullets: stain quality · image quality (robustness figure) · artefacts vs parasites · species & dataset bias · low parasite density · needs prospective clinical validation. Banner: "Decision support, not a replacement."
**Say:**
"The model learned from one hospital, mostly one species, one camera. Our external test shows how much that matters. Poor focus or wrong stain pH lowers performance, which I measured directly. Low parasite density causes misses for humans and machines. So this is a screening aid; a microscopist confirms every flag, and a clinic would need its own prospective validation before using it."

## Slide 10 — Conclusion and future scope  (≈45 s)
**On the slide:** 3 take-aways + future work (thick-film analysis, stain normalisation, multi-site data, prospective study with expert microscopy and PCR, parasite-density estimation). QR or URL to the demo (localhost demo during presentation).
**Say:**
"To conclude: on clean, well-stained images from its own population, the algorithm is fast and consistent; on new images its performance drops, and humans remain essential for confirmation and for anything unusual. The right design is human plus algorithm, with calibration and quality control on both. Thank you — I'm happy to show the live demo."

---
## Likely questions (prepare)
1. *Why thin and not thick films?* Thin films keep cells intact → cell-level classification and species; thick films are more sensitive; a full system would analyse both.
2. *Why is accuracy not enough?* Class balance; in a real smear most cells are uninfected, so precision drops (show the prevalence table).
3. *What is the difference between your two calibrations?* Optical = length scale (µm/pixel); ML = probability reliability.
4. *Why patient-level split?* Cells from one slide look alike; mixing them inflates test scores.
5. *Could this replace the microscopist?* No — screening/decision support; humans confirm flags, handle artefacts and species, and accountability stays with trained staff.
