"""
The cell classifier: MobileNetV2 (ImageNet-pretrained) with a single-logit head.

Output for one cell = probability that the cell is PARASITIZED, after
temperature scaling (probability calibration, Guo et al. 2017).
"""
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torchvision import models

MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


def build_model(pretrained: bool = True) -> nn.Module:
    weights = models.MobileNet_V2_Weights.IMAGENET1K_V1 if pretrained else None
    m = models.mobilenet_v2(weights=weights)
    m.classifier = nn.Sequential(nn.Dropout(0.2), nn.Linear(m.last_channel, 1))
    return m


def to_tensor(batch_uint8: np.ndarray) -> torch.Tensor:
    """(N,H,W,3) uint8 RGB -> normalised float tensor (N,3,H,W)."""
    t = torch.from_numpy(batch_uint8).permute(0, 3, 1, 2).float() / 255.0
    return (t - MEAN) / STD


class CellClassifier:
    """Loads the trained weights + calibration settings and scores cell crops."""

    def __init__(self, ckpt_path: Path):
        ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        self.model = build_model(pretrained=False)
        self.model.load_state_dict(ck["state_dict"])
        self.model.eval()
        self.temperature = float(ck["temperature"])
        self.threshold = float(ck["threshold"])          # chosen on validation set
        self.size = int(ck["size"])
        self.meta = ck.get("meta", {})

    @torch.no_grad()
    def predict_proba(self, cells_uint8: np.ndarray, batch: int = 128) -> np.ndarray:
        out = []
        for i in range(0, len(cells_uint8), batch):
            logits = self.model(to_tensor(cells_uint8[i:i + batch])).squeeze(1)
            out.append(torch.sigmoid(logits / self.temperature).numpy())
        return np.concatenate(out) if out else np.zeros(0)
