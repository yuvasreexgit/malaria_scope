"""Evaluation metrics with confidence intervals (shared by scripts and website)."""
import numpy as np
from scipy import stats


def confusion(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true).astype(bool), np.asarray(y_pred).astype(bool)
    tp = int((y_true & y_pred).sum()); tn = int((~y_true & ~y_pred).sum())
    fp = int((~y_true & y_pred).sum()); fn = int((y_true & ~y_pred).sum())
    return tp, fp, fn, tn


def wilson(k, n, z=1.96):
    """Wilson score 95% CI for a proportion k/n."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def summary(y_true, y_pred):
    tp, fp, fn, tn = confusion(y_true, y_pred)
    sens = tp / max(tp + fn, 1); spec = tn / max(tn + fp, 1)
    prec = tp / max(tp + fp, 1); acc = (tp + tn) / max(tp + tn + fp + fn, 1)
    f1 = 2 * prec * sens / max(prec + sens, 1e-12)
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn,
            "sensitivity": sens, "sensitivity_ci": wilson(tp, tp + fn),
            "specificity": spec, "specificity_ci": wilson(tn, tn + fp),
            "precision": prec, "precision_ci": wilson(tp, tp + fp),
            "accuracy": acc, "accuracy_ci": wilson(tp + tn, tp + tn + fp + fn),
            "f1": f1, "fnr": fn / max(tp + fn, 1), "fpr": fp / max(fp + tn, 1)}


def youden_threshold(y, s):
    """Threshold maximising sensitivity + specificity - 1 (balanced operating point)."""
    from sklearn.metrics import roc_curve
    fpr, tpr, thr = roc_curve(y, s)
    return float(thr[np.argmax(tpr - fpr)])


def ppv_at_prevalence(sens, spec, prev):
    """Precision expected in a population with a different prevalence (Bayes)."""
    return sens * prev / (sens * prev + (1 - spec) * (1 - prev))


def ece(probs, y, bins=10):
    """Expected calibration error + per-bin data for a reliability diagram."""
    probs, y = np.asarray(probs), np.asarray(y)
    edges = np.linspace(0, 1, bins + 1)
    rows, e = [], 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (probs >= lo) & (probs < hi if hi < 1 else probs <= hi)
        if m.sum() == 0:
            continue
        conf, acc = probs[m].mean(), y[m].mean()
        e += m.mean() * abs(conf - acc)
        rows.append((float(lo), float(hi), float(conf), float(acc), int(m.sum())))
    return float(e), rows


def cohen_kappa(a, b):
    a, b = np.asarray(a), np.asarray(b)
    po = (a == b).mean()
    cats = np.union1d(a, b)
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return float((po - pe) / (1 - pe)) if pe < 1 else 1.0


def mcnemar(correct_a, correct_b):
    """Exact McNemar test on paired correctness (same cells, two methods)."""
    correct_a, correct_b = np.asarray(correct_a, bool), np.asarray(correct_b, bool)
    b = int((correct_a & ~correct_b).sum())   # A right, B wrong
    c = int((~correct_a & correct_b).sum())   # A wrong, B right
    p = stats.binomtest(min(b, c), b + c, 0.5).pvalue if b + c > 0 else 1.0
    return {"a_only_correct": b, "b_only_correct": c, "p_value": float(p)}


def patient_bootstrap(y, pred, groups, metric, n=1000, seed=0):
    """95% CI by resampling PATIENTS (cells from one slide are not independent)."""
    rng = np.random.default_rng(seed)
    y, pred, groups = np.asarray(y), np.asarray(pred), np.asarray(groups)
    ug = np.unique(groups)
    idx_by_g = {g: np.nonzero(groups == g)[0] for g in ug}
    vals = []
    for _ in range(n):
        gs = rng.choice(ug, size=len(ug), replace=True)
        idx = np.concatenate([idx_by_g[g] for g in gs])
        v = metric(y[idx], pred[idx])
        if np.isfinite(v):
            vals.append(v)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))
