"""
Patient-level train / validation / test split of the NIH malaria cell dataset,
plus a cached, resized image array so training runs fast on a CPU laptop.

WHY PATIENT-LEVEL?
  Cells from the same slide look alike (same stain batch, same smear thickness,
  same camera exposure). If cells from one patient appear in both training and
  test sets, the test score partly measures "have I seen this slide before?"
  rather than "can I recognise a parasite?". Splitting by patient avoids this
  leakage and gives a more honest estimate.

The slide/patient code is the file-name prefix before "_IMG", e.g.
  C100P61ThinF_IMG_20150918_144104_cell_162.png  ->  C100P61
  C206ThinF_IMG_..._cell_5.png                    ->  C206   (healthy donor)

Outputs
  data/splits/nih_split.csv     one row per image: path, label, patient, split
  data/cache/nih_<size>.npz     uint8 image array + labels + split codes

Usage:  python scripts/make_splits.py
"""
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from malariascope.core.cells import load_cell_square  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NIH = ROOT / "data" / "raw" / "nih" / "cell_images"
OUT_SPLIT = ROOT / "data" / "splits"
OUT_CACHE = ROOT / "data" / "cache"
SEED = 42
FRACTIONS = {"train": 0.70, "val": 0.15, "test": 0.15}
SIZE = 96  # model input size in pixels


def patient_code(name: str) -> str:
    code = name.split("_IMG")[0]
    return re.sub(r"_?[Tt]hin[Ff]$", "", code)


def main() -> None:
    rows = []
    for label, cls in ((1, "Parasitized"), (0, "Uninfected")):
        for p in sorted((NIH / cls).glob("*.png")):
            rows.append({"path": str(p.relative_to(ROOT)), "label": label,
                         "patient": patient_code(p.name)})
    df = pd.DataFrame(rows)

    # Patients that contributed at least one parasitized cell = "infected patients".
    pat = df.groupby("patient")["label"].agg(["sum", "count"])
    infected = pat.index[pat["sum"] > 0].to_numpy()
    healthy = pat.index[pat["sum"] == 0].to_numpy()

    # Stratify the patient split so infected and healthy donors are spread evenly.
    rng = np.random.default_rng(SEED)
    assign = {}
    for group in (infected, healthy):
        g = rng.permutation(group)
        n_tr = int(round(FRACTIONS["train"] * len(g)))
        n_va = int(round(FRACTIONS["val"] * len(g)))
        for i, pid in enumerate(g):
            assign[pid] = "train" if i < n_tr else ("val" if i < n_tr + n_va else "test")
    df["split"] = df["patient"].map(assign)

    OUT_SPLIT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_SPLIT / "nih_split.csv", index=False)

    print(f"patients: {len(pat)} ({len(infected)} with parasitized cells, {len(healthy)} without)")
    summary = df.groupby(["split", "label"]).size().unstack(fill_value=0)
    summary.columns = ["uninfected", "parasitized"]
    summary["patients"] = df.groupby("split")["patient"].nunique()
    print(summary)
    # Sanity check: no patient in more than one split.
    assert df.groupby("patient")["split"].nunique().max() == 1

    # Cache resized images (square, aspect kept, black padding like the original crops).
    OUT_CACHE.mkdir(parents=True, exist_ok=True)
    X = np.zeros((len(df), SIZE, SIZE, 3), dtype=np.uint8)
    for i, p in enumerate(df["path"]):
        X[i] = load_cell_square(ROOT / p, SIZE)
        if i % 5000 == 0:
            print(f"  cached {i}/{len(df)}")
    split_code = df["split"].map({"train": 0, "val": 1, "test": 2}).to_numpy(np.int8)
    np.savez_compressed(OUT_CACHE / f"nih_{SIZE}.npz", X=X, y=df["label"].to_numpy(np.int8),
                        split=split_code)
    print("saved", OUT_CACHE / f"nih_{SIZE}.npz")


if __name__ == "__main__":
    main()
