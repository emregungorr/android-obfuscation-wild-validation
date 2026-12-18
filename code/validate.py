"""Reproduce the real-world threshold selection and manual validation.

Reads only the files in ../data:
  llm_labels.csv     LLM-labeled tuning sample (threshold selection)
  manual_labels.csv  manually labeled validation sample (600 methods)
  strata.csv         sampling strata and their sizes (for the weighted measures)
  thresholds.json    thresholds used in the paper

Usage:  python validate.py [--data DIR] [--boot 2000]

The ensemble decision for a method is  score >= t ; for string encryption the
method must, in addition, contain a decoding pattern (column se_decoding_pattern,
produced by se_rule.py on the method's bytecode).

Weighted measures weight each LLM-labeled method by N_h / n_h, the number of
analyzed methods in its sampling stratum (technique x corpus x stratum_detected,
strata.csv) divided by the number of labeled methods in that stratum.

On the manual sample the reference is the blind manual label
(manual_label_blind); the label after the author's review of the disagreements
with the LLM (manual_label_reviewed) is only compared with the LLM labels.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

__version__ = "1.2.0"
GRID = np.round(np.arange(0.01, 1.0, 0.01), 2)
CV_SEED = 20261215
BOOT_SEED = 20261120
TECHNIQUES = ("renaming", "control_flow", "string_encryption")


def f1(y: np.ndarray, p: np.ndarray) -> float:
    tp = int((y & p).sum()); fp = int((~y & p).sum()); fn = int((y & ~p).sum())
    return 200 * tp / (2 * tp + fp + fn) if tp else 0.0


def prf(y: np.ndarray, p: np.ndarray) -> tuple[float, float, float]:
    tp = int((y & p).sum()); fp = int((~y & p).sum()); fn = int((y & ~p).sum())
    pr = 100 * tp / (tp + fp) if tp + fp else np.nan
    rc = 100 * tp / (tp + fn) if tp + fn else np.nan
    return pr, rc, f1(y, p)


def kappa(a: np.ndarray, b: np.ndarray) -> float:
    a = np.asarray(a, float); b = np.asarray(b, float)
    po = (a == b).mean(); pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def weighted_prf(w: np.ndarray, y: np.ndarray, p: np.ndarray) -> tuple[float, float, float]:
    tp = (w * (y & p)).sum(); fp = (w * (~y & p)).sum(); fn = (w * (y & ~p)).sum()
    pr = 100 * tp / (tp + fp) if tp + fp else np.nan
    rc = 100 * tp / (tp + fn) if tp + fn else np.nan
    return pr, rc, (200 * tp / (2 * tp + fp + fn) if tp else 0.0)


def decide(d: pd.DataFrame, t: float) -> np.ndarray:
    p = d.ensemble_score.values >= t
    if (d.technique == "string_encryption").all():
        p &= d.se_decoding_pattern.fillna("").astype(str).ne("").values
    return p


def select(d: pd.DataFrame) -> tuple[float, float]:
    y = d.y.values.astype(bool)
    f = np.array([f1(y, decide(d, t)) for t in GRID])
    return float(GRID[int(np.argmax(f))]), float(f.max())


def cross_validate(d: pd.DataFrame) -> tuple[float, list[float]]:
    """Five folds grouped by application; the threshold is selected on four folds."""
    apps = np.array(sorted(d.app.unique()), dtype=object)
    np.random.default_rng(CV_SEED).shuffle(apps)
    fold = d.app.map({a: i % 5 for i, a in enumerate(apps)}).values
    p = np.zeros(len(d), bool); ts = []
    for i in range(5):
        t, _ = select(d[fold != i]); ts.append(t)
        p[fold == i] = decide(d[fold == i], t)
    return f1(d.y.values.astype(bool), p), ts


def bootstrap(d: pd.DataFrame, fn, b: int) -> np.ndarray:
    """Percentile bootstrap over applications, resampled within each corpus."""
    rng = np.random.default_rng(BOOT_SEED); out = []
    groups = [{a: x.index.values for a, x in g.groupby("app")} for _, g in d.groupby("corpus")]
    for _ in range(b):
        ix = np.concatenate([np.concatenate([g[a] for a in rng.choice(list(g), len(g))]) for g in groups])
        out.append(fn(d.loc[ix]))
    return np.nanpercentile(np.array(out, float), [2.5, 97.5], axis=0)


def stratum_weights(d: pd.DataFrame, strata: pd.DataFrame) -> np.ndarray | None:
    """W = N_h / n_h; None if a stratum size of this technique is not available."""
    key = ["technique", "corpus", "stratum_detected"]
    m = d[key].merge(strata[key + ["N_h"]], on=key, how="left")
    if m.N_h.isna().any():
        return None
    n_h = d.groupby(key).method_id.transform("size").values
    return m.N_h.values.astype(float) / n_h


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[1] / "data"))
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args()
    data = Path(a.data)

    print("Threshold selection (LLM labels; 'unsure' counts as 'no')")
    print(f"{'technique':18} {'n':>5} {'apps':>4} {'thr':>5} {'F1':>5} {'CV F1':>6}  fold thresholds            agreement  kappa")
    lab = pd.read_csv(data / "llm_labels.csv")
    lab["y"] = (lab.llm_answer == "yes").astype(int)
    strata = pd.read_csv(data / "strata.csv")
    selected = {}; weighted = {}
    for tech in TECHNIQUES:
        d = lab[lab.technique == tech].reset_index(drop=True)
        t, fb = select(d); cvf, ts = cross_validate(d); selected[tech] = t
        p = decide(d, t)
        print(f"{tech:18} {len(d):5d} {d.app.nunique():4d} {t:5.2f} {fb:5.1f} {cvf:6.1f}  "
              f"{', '.join(f'{x:.2f}' for x in ts):26} {100 * (d.y.values == p).mean():8.1f}  {kappa(d.y.values, p):5.2f}")
        w = stratum_weights(d, strata)
        if w is not None:
            y = d.y.values.astype(bool)
            fw = np.array([weighted_prf(w, y, decide(d, g))[2] for g in GRID])
            weighted[tech] = (float(GRID[int(np.argmax(fw))]), weighted_prf(w, y, p))
        else:
            weighted[tech] = None

    paper = json.loads((data / "thresholds.json").read_text(encoding="utf-8"))
    for tech in TECHNIQUES:
        assert abs(paper[tech] - selected[tech]) < 1e-9, (tech, paper[tech], selected[tech])
    print("Selected thresholds equal thresholds.json.\n")

    print("Weighted by stratum size (N_h / n_h, strata.csv), against the LLM labels")
    print(f"{'technique':18} {'weighted F1-max thr':>19}  precision / recall / F1 at the selected threshold")
    for tech in TECHNIQUES:
        if weighted[tech] is None:
            print(f"{tech:18} {'n/a':>19}  (a stratum size is missing in strata.csv)")
        else:
            tw, (pr, rc, ff) = weighted[tech]
            print(f"{tech:18} {tw:19.2f}  {pr:.1f} / {rc:.1f} / {ff:.1f}")
    print()

    print(f"Manual validation (B = {a.boot} bootstrap resamples over applications)")
    man = pd.read_csv(data / "manual_labels.csv")
    unit = ["technique", "app", "class", "method", "n_params"]
    both = len(lab.merge(man, on=unit))
    print(f"Methods in both samples (same technique, application, class, name and number of parameters): {both}")
    print("Reference: blind manual labels (manual_label_blind)")
    print(f"Reference differs from LLM: {int((man.manual_label_blind != man.llm_label).sum())} of {len(man)} methods")
    for tech in TECHNIQUES:
        d = man[man.technique == tech].reset_index(drop=True)
        h = d.manual_label_blind.values.astype(int); l = d.llm_label.values.astype(int)
        r = d.manual_label_reviewed.values.astype(int)
        m = decide(d, paper[tech]).astype(int)
        pr, rc, ff = prf(h.astype(bool), m.astype(bool))

        def stat(x: pd.DataFrame) -> np.ndarray:
            mm = decide(x, paper[tech])
            y = x.manual_label_blind.values
            return np.array(list(prf(y.astype(bool), mm)) + [kappa(y, mm)])
        ci = bootstrap(d, stat, a.boot)
        print(f"{tech}: n={len(d)}, apps={d.app.nunique()}, positive reference labels={h.sum()}")
        print(f"  blind-LLM agreement          {100 * (h == l).mean():.1f}%  kappa {kappa(h, l):.2f}  (differ: {int((h != l).sum())} methods)")
        print(f"  reviewed-LLM agreement       {100 * (r == l).mean():.1f}%  kappa {kappa(r, l):.2f}")
        print(f"  ensemble-reference agreement {100 * (h == m).mean():.1f}%  kappa {kappa(h, m):.2f}  95% CI [{ci[0, 3]:.2f}, {ci[1, 3]:.2f}]")
        print(f"  ensemble-LLM agreement       {100 * (l == m).mean():.1f}%  kappa {kappa(l, m):.2f}")
        print(f"  ensemble P / R / F1          {pr:.1f} / {rc:.1f} / {ff:.1f}   F1 95% CI [{ci[0, 2]:.1f}, {ci[1, 2]:.1f}]")


if __name__ == "__main__":
    main()
