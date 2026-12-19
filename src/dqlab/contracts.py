"""Declarative data contracts and quality scoring.

Modeled on the ideas behind Great Expectations expectation suites, Soda checks,
Pandera schemas and the Open Data Contract Standard: the contract lives in YAML,
is versioned in git, and is enforced by code in the pipeline.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


@dataclass
class Violation:
    column: str
    rule: str
    severity: str  # "error" blocks the pipeline, "warn" is reported only
    failed_rows: int
    total_rows: int
    detail: str = ""

    @property
    def failed_pct(self) -> float:
        return 100.0 * self.failed_rows / self.total_rows if self.total_rows else 0.0


def load_contract(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        contract = yaml.safe_load(fh)
    for key in ("dataset", "version", "columns"):
        if key not in contract:
            raise ValueError(f"contract missing required key: {key}")
    return contract


_DTYPE_CHECKS = {
    "int": pd.api.types.is_integer_dtype,
    "float": pd.api.types.is_float_dtype,
    "number": pd.api.types.is_numeric_dtype,
    "string": lambda s: pd.api.types.is_string_dtype(s) or pd.api.types.is_object_dtype(s),
    "datetime": pd.api.types.is_datetime64_any_dtype,
    "bool": pd.api.types.is_bool_dtype,
}


def validate(df: pd.DataFrame, contract: dict[str, Any]) -> list[Violation]:
    n = len(df)
    out: list[Violation] = []
    tol = contract.get("max_null_fraction_default", 0.0)

    for col, spec in contract["columns"].items():
        sev = spec.get("severity", "error")
        if col not in df.columns:
            out.append(Violation(col, "column_exists", "error", n, n, "column missing"))
            continue
        s = df[col]

        want = spec.get("type")
        if want and not _DTYPE_CHECKS[want](s):
            out.append(Violation(col, "dtype", sev, n, n, f"expected {want}, got {s.dtype}"))
            continue  # value checks are meaningless on the wrong type

        nulls = int(s.isna().sum())
        if not spec.get("nullable", True):
            allowed = spec.get("max_null_fraction", tol)
            if nulls / max(n, 1) > allowed:
                out.append(Violation(col, "not_null", sev, nulls, n))

        nn = s.dropna()
        if spec.get("unique") and nn.duplicated().any():
            out.append(Violation(col, "unique", sev, int(nn.duplicated().sum()), n))
        if "min" in spec:
            bad = int((nn < spec["min"]).sum())
            if bad:
                out.append(Violation(col, f"min>={spec['min']}", sev, bad, n))
        if "max" in spec:
            bad = int((nn > spec["max"]).sum())
            if bad:
                out.append(Violation(col, f"max<={spec['max']}", sev, bad, n))
        if "allowed" in spec:
            bad = int((~nn.isin(spec["allowed"])).sum())
            if bad:
                out.append(Violation(col, "allowed_values", sev, bad, n))
        if "regex" in spec:
            bad = int((~nn.astype(str).str.match(spec["regex"])).sum())
            if bad:
                out.append(Violation(col, "regex", sev, bad, n))

    ds = contract.get("dataset_rules", {})
    if "min_rows" in ds and n < ds["min_rows"]:
        out.append(Violation("*", f"min_rows>={ds['min_rows']}", "error", n, n, f"got {n}"))
    if "freshness" in ds:
        f = ds["freshness"]
        col = f["column"]
        if col in df.columns and n:
            age = pd.Timestamp.now(tz=None) - pd.to_datetime(df[col]).max()
            if age > pd.Timedelta(hours=f["max_age_hours"]):
                out.append(Violation(col, "freshness", f.get("severity", "error"), 1, 1,
                                     f"newest record is {age} old"))
    return out


def quality_scores(df: pd.DataFrame, contract: dict[str, Any], violations: list[Violation]) -> dict[str, float]:
    """Four classic data quality dimensions, each in [0, 1]."""
    n = max(len(df), 1)
    cols = [c for c in contract["columns"] if c in df.columns]
    completeness = 1 - df[cols].isna().sum().sum() / (n * max(len(cols), 1))
    uniq_cols = [c for c, sp in contract["columns"].items() if sp.get("unique") and c in df.columns]
    uniqueness = 1.0 if not uniq_cols else 1 - sum(df[c].dropna().duplicated().sum() for c in uniq_cols) / (n * len(uniq_cols))
    rule_rows = [v for v in violations if v.rule not in ("not_null", "unique", "column_exists")]
    validity = 1 - min(1.0, sum(v.failed_rows for v in rule_rows) / (n * max(len(cols), 1)))
    return {
        "completeness": round(float(completeness), 4),
        "uniqueness": round(float(uniqueness), 4),
        "validity": round(float(validity), 4),
        "overall": round(float((completeness + uniqueness + validity) / 3), 4),
    }


def to_dicts(violations: list[Violation]) -> list[dict]:
    return [{**asdict(v), "failed_pct": round(v.failed_pct, 3)} for v in violations]
