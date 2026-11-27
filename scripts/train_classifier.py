"""
Train the MobileNetV2 cell classifier on the NIH training patients (CPU).

Steps
  1. Fine-tune ImageNet-pretrained MobileNetV2 on 96x96 cell crops.
     Augmentation: flips / 90-degree rotations (a cell has no "up"), and
     brightness / per-channel colour gain (simulates stain and camera variation).
  2. Keep the epoch with the best VALIDATION ROC-AUC (test set never touched).
  3. Probability calibration: fit a temperature T on validation logits
     (Guo et al. 2017) so that probabilities are better calibrated.
  4. Screening threshold: smallest-FP threshold that still gives >= 95%
     sensitivity on the validation set (missing an infection is the worse error).

Usage:  python scripts/train_classifier.py [--epochs 8]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from malariascope.core.model import build_model, to_tensor  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
TARGET_SENS = 0.95


def augment(xb: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    xb = xb.copy()
    for i in range(len(xb)):
        img = np.rot90(xb[i], k=rng.integers(4))
        if rng.random() < 0.5:
            img = img[:, ::-1]
        fg = img.sum(axis=2) > 0                          # leave black background black
        gain = rng.uniform(0.85, 1.15) * rng.uniform(0.92, 1.08, size=3)
        f = img.astype(np.float32)
        f[fg] = np.clip(f[fg] * gain, 0, 255)
        xb[i] = f.astype(np.uint8)
    return xb


@torch.no_grad()
def logits_of(model, X, batch=256):
    model.eval()
    return np.concatenate([model(to_tensor(X[i:i + batch])).squeeze(1).numpy()
                           for i in range(0, len(X), batch)])


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    z = torch.tensor(logits, dtype=torch.float32)
    t = torch.tensor(y, dtype=torch.float32)
    log_T = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([log_T], lr=0.1, max_iter=200)
    loss_fn = nn.BCEWithLogitsLoss()

    def closure():
        opt.zero_grad()
        loss = loss_fn(z / log_T.exp(), t)
        loss.backward()
        return loss
    opt.step(closure)
    return float(log_T.exp())


def threshold_for_sensitivity(p: np.ndarray, y: np.ndarray, target: float) -> float:
    pos = np.sort(p[y == 1])
    # highest threshold such that at least `target` of positives are >= threshold
    k = int(np.floor((1 - target) * len(pos)))
    return float(pos[k])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=5e-4)
    args = ap.parse_args()

    torch.manual_seed(SEED)
    torch.set_num_threads(4)
    rng = np.random.default_rng(SEED)

    d = np.load(ROOT / "data" / "cache" / "nih_96.npz")
    X, y, split = d["X"], d["y"].astype(np.float32), d["split"]
    Xtr, ytr = X[split == 0], y[split == 0]
    Xva, yva = X[split == 1], y[split == 1]
    print(f"train {len(Xtr)}  val {len(Xva)}  (test set not loaded)", flush=True)

    model = build_model(pretrained=True)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    steps = args.epochs * int(np.ceil(len(Xtr) / args.batch))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=steps, pct_start=0.15)
    loss_fn = nn.BCEWithLogitsLoss()

    out_dir = ROOT / "models"
    out_dir.mkdir(exist_ok=True)
    history, best_auc, best_state = [], -1, None
    t_start = time.time()
    for ep in range(1, args.epochs + 1):
        model.train()
        order = rng.permutation(len(Xtr))
        run_loss, t0 = 0.0, time.time()
        for bi, i in enumerate(range(0, len(order), args.batch)):
            idx = order[i:i + args.batch]
            xb = to_tensor(augment(Xtr[idx], rng))
            yb = torch.from_numpy(ytr[idx])
            opt.zero_grad()
            loss = loss_fn(model(xb).squeeze(1), yb)
            loss.backward()
            opt.step()
            sched.step()
            run_loss += loss.item() * len(idx)
            if bi % 50 == 0:
                print(f"  ep{ep} batch {bi} loss {loss.item():.3f} ({time.time()-t0:.0f}s)", flush=True)
        zva = logits_of(model, Xva)
        auc = roc_auc_score(yva, zva)
        acc = ((zva > 0) == (yva == 1)).mean()
        history.append({"epoch": ep, "train_loss": run_loss / len(Xtr), "val_auc": auc,
                        "val_acc@0.5": float(acc), "seconds": time.time() - t0})
        print(f"epoch {ep}: train loss {run_loss/len(Xtr):.4f}  val AUC {auc:.4f}  "
              f"val acc {acc:.4f}  ({time.time()-t0:.0f}s)", flush=True)
        if auc > best_auc:
            best_auc, best_state = auc, {k: v.clone() for k, v in model.state_dict().items()}
            save_checkpoint(model, best_state, Xva, yva, best_auc, args, t_start, len(Xtr), out_dir)
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results" / "training_history.json").write_text(json.dumps(history, indent=2))
    print(f"done (total {(time.time()-t_start)/60:.1f} min)")


def save_checkpoint(model, best_state, Xva, yva, best_auc, args, t_start, n_train, out_dir):
    """Calibrate + choose threshold on validation, then save. Called after every improving epoch
    so an interrupted run still leaves a usable model."""
    current = {k: v.clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state)
    zva = logits_of(model, Xva)
    T = fit_temperature(zva, yva)
    pva = 1 / (1 + np.exp(-zva / T))
    thr = threshold_for_sensitivity(pva, yva, TARGET_SENS)
    print(f"best val AUC {best_auc:.4f}; temperature T={T:.3f}; threshold for "
          f">= {TARGET_SENS:.0%} val sensitivity = {thr:.4f}", flush=True)

    torch.save({"state_dict": best_state, "temperature": T, "threshold": thr, "size": 96,
                "meta": {"arch": "MobileNetV2 (ImageNet-pretrained, fine-tuned)",
                         "train_cells": int(n_train), "val_cells": int(len(Xva)),
                         "best_val_auc": float(best_auc), "target_sensitivity": TARGET_SENS,
                         "epochs": args.epochs, "train_minutes": (time.time() - t_start) / 60}},
               out_dir / "mobilenetv2_malaria.pt")
    model.load_state_dict(current)
    print("saved models/mobilenetv2_malaria.pt", flush=True)


if __name__ == "__main__":
    main()
