"""Training/serving data drift detection.

Implements the same statistics used by Evidently, whylogs and NannyML:
Population Stability Index (PSI) and the two-sample Kolmogorov-Smirnov test
for numeric features, PSI over category frequencies for categorical ones.

PSI rule of thumb (industry convention): <0.1 stable, 0.1-0.25 moderate, >0.25 major.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

EPS = 1e-6


def psi_numeric(ref: pd.Series, cur: pd.Series, bins: int = 10) -> float:
    ref, cur = ref.dropna().to_numpy(float), cur.dropna().to_numpy(float)
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    p = np.histogram(ref, edges)[0] / len(ref)
    q = np.histogram(cur, edges)[0] / max(len(cur), 1)
    p, q = np.clip(p, EPS, None), np.clip(q, EPS, None)
    return float(np.sum((q - p) * np.log(q / p)))


def psi_categorical(ref: pd.Series, cur: pd.Series) -> float:
    cats = sorted(set(ref.dropna().unique()) | set(cur.dropna().unique()), key=str)
    p = ref.value_counts(normalize=True).reindex(cats).fillna(0).to_numpy()
    q = cur.value_counts(normalize=True).reindex(cats).fillna(0).to_numpy()
    p, q = np.clip(p, EPS, None), np.clip(q, EPS, None)
    return float(np.sum((q - p) * np.log(q / p)))


def severity(psi: float, warn: float = 0.1, fail: float = 0.25) -> str:
    return "fail" if psi >= fail else "warn" if psi >= warn else "ok"


def drift_report(ref: pd.DataFrame, cur: pd.DataFrame, warn: float = 0.1, fail: float = 0.25,
                 exclude: tuple[str, ...] = ()) -> dict:
    """`exclude` should hold identifiers/PII: they are unique per row and always "drift"."""
    rows = []
    for col in ref.columns.intersection(cur.columns):
        if col in exclude:
            continue
        if pd.api.types.is_numeric_dtype(ref[col]):
            psi = psi_numeric(ref[col], cur[col])
            ks = stats.ks_2samp(ref[col].dropna(), cur[col].dropna())
            rows.append({"feature": col, "kind": "numeric", "psi": round(psi, 4),
                         "ks_stat": round(float(ks.statistic), 4), "ks_pvalue": float(ks.pvalue),
                         "status": severity(psi, warn, fail)})
        elif not pd.api.types.is_datetime64_any_dtype(ref[col]):
            psi = psi_categorical(ref[col], cur[col])
            rows.append({"feature": col, "kind": "categorical", "psi": round(psi, 4),
                         "ks_stat": None, "ks_pvalue": None, "status": severity(psi, warn, fail)})
    drifted = [r["feature"] for r in rows if r["status"] == "fail"]
    return {"features": rows, "drifted_features": drifted,
            "share_drifted": round(len(drifted) / max(len(rows), 1), 3)}
