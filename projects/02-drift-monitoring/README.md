# 02 · Training/serving drift monitoring

**Modeled on:** Evidently, NannyML, whylogs, Deepchecks.

**Idea:** compare each serving batch with the training reference, per feature, using PSI and a KS test.

## Run it
```bash
make data
PYTHONPATH=src python - <<'PY'
import pandas as pd
from dqlab import drift
ref = pd.read_csv("data/customers_train.csv")
cur = pd.read_csv("data/customers_serving_bad.csv")
rep = drift.drift_report(ref, cur, exclude=("customer_id", "email"))
print(rep["drifted_features"])
PY
```

## Things to notice
- Identifier and PII columns must be excluded; they are unique per row and always "drift" (the gate derives the exclusion from the contract).
- PSI thresholds (0.1 / 0.25) are conventions. Calibrate them on your own history.
- Drift is not the same as harm. Pair it with performance monitoring once labels arrive.

## Exercises
1. Add a rolling window: compare the last 7 days against the reference.
2. Add a Jensen-Shannon distance and compare its alerts with PSI.
3. Trigger a retraining job when `share_drifted` stays above 0.2 for three runs.
