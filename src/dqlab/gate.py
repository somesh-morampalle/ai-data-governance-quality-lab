"""Quality gate: contract validation + drift check + lineage, as one CLI.

    python -m dqlab.gate --data data/customers_serving.csv \
        --reference data/customers_train.csv --contract contracts/customers.yaml

Exit code 0 = pass, 1 = blocked. Intended to run in CI or as an orchestrator
(Airflow/Dagster/Prefect) task before training or batch scoring.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from . import contracts, drift, lineage


def run_gate(data: str, reference: str | None, contract_path: str, out_dir: str = "reports",
             lineage_path: str | None = "reports/lineage.jsonl", fail_psi: float = 0.25,
             max_drifted_share: float = 0.2) -> dict:
    df = pd.read_csv(data, parse_dates=["signup_date", "last_updated"])
    contract = contracts.load_contract(contract_path)
    run_id = lineage.new_run_id()
    in_ds = lineage.dataset("file", data, df)
    if lineage_path:
        lineage.emit(lineage.run_event("START", "quality_gate", run_id, [in_ds], []), lineage_path)

    violations = contracts.validate(df, contract)
    scores = contracts.quality_scores(df, contract, violations)
    errors = [v for v in violations if v.severity == "error"]

    drift_rep = None
    if reference:
        ref = pd.read_csv(reference, parse_dates=["signup_date", "last_updated"])
        skip = tuple(c for c, sp in contract["columns"].items() if sp.get("unique") or sp.get("pii"))
        drift_rep = drift.drift_report(ref, df, fail=fail_psi, exclude=skip)

    reasons = [f"{v.column}: {v.rule} ({v.failed_rows}/{v.total_rows})" for v in errors]
    if drift_rep and drift_rep["share_drifted"] > max_drifted_share:
        reasons.append(f"drift: {drift_rep['drifted_features']} (share {drift_rep['share_drifted']})")
    passed = not reasons

    report = {"dataset": contract["dataset"], "contract_version": contract["version"],
              "passed": passed, "block_reasons": reasons, "scores": scores,
              "violations": contracts.to_dicts(violations), "drift": drift_rep}
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "quality_report.json").write_text(json.dumps(report, indent=2, default=str))

    if lineage_path:
        out_ds = lineage.dataset("file", f"{out_dir}/quality_report.json", quality=scores)
        lineage.emit(lineage.run_event("COMPLETE" if passed else "FAIL", "quality_gate", run_id,
                                       [in_ds], [out_ds]), lineage_path)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--reference")
    ap.add_argument("--contract", required=True)
    ap.add_argument("--out-dir", default="reports")
    ap.add_argument("--fail-psi", type=float, default=0.25)
    a = ap.parse_args(argv)
    rep = run_gate(a.data, a.reference, a.contract, a.out_dir, fail_psi=a.fail_psi)
    print(f"dataset={rep['dataset']} passed={rep['passed']} scores={rep['scores']}")
    for r in rep["block_reasons"]:
        print("  BLOCKED:", r)
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
