"""Generate synthetic customer data: a clean training set, a healthy serving batch,
and a deliberately broken serving batch (schema violations + drift)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent


def make(n: int, seed: int, *, drift: bool = False, defects: bool = False) -> pd.DataFrame:
    r = np.random.default_rng(seed)
    plan = r.choice(["free", "basic", "premium"], n, p=[0.5, 0.35, 0.15] if not drift else [0.2, 0.3, 0.5])
    spend = np.where(plan == "free", 0, np.where(plan == "basic", 15, 45)) + r.normal(0, 3, n)
    if drift:
        spend = spend * 1.8 + 20
    df = pd.DataFrame({
        "customer_id": np.arange(seed * 100_000, seed * 100_000 + n),
        "email": [f"user{seed}_{i}@example.com" for i in range(n)],
        "age": np.clip(r.normal(40 if not drift else 29, 11, n), 18, 90).round(),
        "country": r.choice(["US", "GB", "DE", "IN", "BR"], n),
        "plan": plan,
        "monthly_spend": np.clip(spend, 0, None).round(2),
        "tenure_months": r.integers(0, 120, n),
        "signup_date": pd.Timestamp("2022-01-01") + pd.to_timedelta(r.integers(0, 900, n), "D"),
        "last_updated": pd.Timestamp("2026-12-01"),
        "churned": r.binomial(1, 0.18, n),
    })
    if defects:
        idx = r.choice(n, size=int(n * 0.08), replace=False)
        df.loc[idx[: len(idx) // 3], "age"] = np.nan
        df.loc[idx[len(idx) // 3: 2 * len(idx) // 3], "country"] = "XX"
        df.loc[idx[2 * len(idx) // 3:], "monthly_spend"] = -99.0
        df.loc[r.choice(n, 15, replace=False), "email"] = "not-an-email"
        df.loc[5, "customer_id"] = df.loc[4, "customer_id"]  # duplicate key
    return df


if __name__ == "__main__":
    make(5000, 1).to_csv(HERE / "customers_train.csv", index=False)
    make(2000, 2).to_csv(HERE / "customers_serving_ok.csv", index=False)
    make(2000, 3, drift=True, defects=True).to_csv(HERE / "customers_serving_bad.csv", index=False)
    print("wrote 3 CSVs to", HERE)
