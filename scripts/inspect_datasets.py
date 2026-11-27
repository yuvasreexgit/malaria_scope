"""
Inspect the two public datasets before any modelling.

Answers the questions the methodology depends on:
  * NIH: how many cells per class? Can a patient/slide ID be parsed from file names
    (needed for a patient-level train/val/test split)? What sizes are the crops?
  * BBBC041: how many images, cells and categories? Image size? Train/test split?

Usage:  python scripts/inspect_datasets.py <nih_root> <bbbc_root>
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image


def inspect_nih(root: Path) -> None:
    print("=" * 60, "\nNIH / NLM malaria cell images\n" + "=" * 60)
    files = {}
    for cls in ("Parasitized", "Uninfected"):
        d = next(root.rglob(cls), None)
        if d is None:
            print(f"  folder {cls} not found"); return
        files[cls] = sorted(p for p in d.glob("*.png"))
        print(f"  {cls:12s}: {len(files[cls]):6d} images   (folder: {d})")

    # File names look like  C100P61ThinF_IMG_20150918_144104_cell_162.png
    # -> 'C100P61' is taken as the slide/patient code.
    pat = re.compile(r"^(C\d+P\d+)")
    for cls, fl in files.items():
        ids = Counter()
        unparsed = 0
        for p in fl:
            m = pat.match(p.name)
            if m:
                ids[m.group(1)] += 1
            else:
                unparsed += 1
        print(f"  {cls:12s}: {len(ids)} distinct patient codes, {unparsed} unparsed names; "
              f"cells/patient min={min(ids.values())} median={sorted(ids.values())[len(ids)//2]} max={max(ids.values())}")
        print(f"     examples: {fl[0].name} | {fl[-1].name}")
    overlap = set(re.match(r'^(C\d+P\d+)', p.name).group(1) for p in files['Parasitized'] if pat.match(p.name)) & \
              set(re.match(r'^(C\d+P\d+)', p.name).group(1) for p in files['Uninfected'] if pat.match(p.name))
    print(f"  patient codes present in BOTH classes: {len(overlap)}")

    sizes = [Image.open(p).size for cls in files for p in files[cls][::200]]
    ws, hs = zip(*sizes)
    print(f"  crop size (sampled {len(sizes)}): width {min(ws)}-{max(ws)}, height {min(hs)}-{max(hs)}, "
          f"median ~{sorted(ws)[len(ws)//2]}x{sorted(hs)[len(hs)//2]}")


def inspect_bbbc(root: Path) -> None:
    print("=" * 60, "\nBBBC041 P. vivax whole-field images\n" + "=" * 60)
    for split in ("training.json", "test.json"):
        jf = next(root.rglob(split), None)
        if jf is None:
            print(f"  {split} not found"); continue
        data = json.loads(jf.read_text())
        cats = Counter(o["category"] for im in data for o in im["objects"])
        shapes = Counter((im["image"]["shape"]["r"], im["image"]["shape"]["c"]) for im in data)
        n_cells = sum(cats.values())
        print(f"  {split}: {len(data)} images, {n_cells} objects")
        for c, n in cats.most_common():
            print(f"     {c:14s} {n:6d}  ({100*n/n_cells:.1f}%)")
        print(f"     image shapes (rows x cols): {dict(shapes)}")
        print(f"     example path: {data[0]['image']['pathname']}")


if __name__ == "__main__":
    inspect_nih(Path(sys.argv[1]))
    inspect_bbbc(Path(sys.argv[2]))
