import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "data"))

import generate  # noqa: E402
from dqlab import contracts, drift, gate, lineage  # noqa: E402

CONTRACT = ROOT / "contracts" / "customers.yaml"


@pytest.fixture(scope="module")
def contract():
    return contracts.load_contract(CONTRACT)


def test_clean_data_passes_contract(contract):
    df = generate.make(1000, 1)
    errors = [v for v in contracts.validate(df, contract) if v.severity == "error"]
    assert errors == []


def test_defective_data_is_caught(contract):
    df = generate.make(1000, 3, defects=True)
    rules = {(v.column, v.rule) for v in contracts.validate(df, contract)}
    assert ("customer_id", "unique") in rules
    assert ("country", "allowed_values") in rules
    assert ("monthly_spend", "min>=0") in rules
    assert ("email", "regex") in rules
    assert ("age", "not_null") in rules


def test_missing_column_and_wrong_dtype(contract):
    df = generate.make(600, 1).drop(columns=["plan"])
    df["age"] = df["age"].astype(str)
    found = {(v.column, v.rule) for v in contracts.validate(df, contract)}
    assert ("plan", "column_exists") in found
    assert ("age", "dtype") in found


def test_scores_drop_with_defects(contract):
    good, bad = generate.make(1000, 1), generate.make(1000, 3, defects=True)
    sg = contracts.quality_scores(good, contract, contracts.validate(good, contract))
    sb = contracts.quality_scores(bad, contract, contracts.validate(bad, contract))
    assert sg["overall"] > sb["overall"]
    assert sg["completeness"] == 1.0


def test_psi_identical_is_near_zero_and_shift_is_large():
    a, b = generate.make(4000, 1), generate.make(4000, 2)
    assert drift.psi_numeric(a["age"], b["age"]) < 0.05
    c = generate.make(4000, 3, drift=True)
    assert drift.psi_numeric(a["monthly_spend"], c["monthly_spend"]) > 0.25
    assert drift.psi_categorical(a["plan"], c["plan"]) > 0.25


def test_drift_report_flags_drifted_features():
    rep = drift.drift_report(generate.make(4000, 1), generate.make(4000, 3, drift=True))
    assert {"age", "plan", "monthly_spend"} <= set(rep["drifted_features"])
    assert "country" not in rep["drifted_features"]


def test_gate_passes_healthy_and_blocks_bad(tmp_path):
    d = tmp_path
    generate.make(3000, 1).to_csv(d / "train.csv", index=False)
    generate.make(1500, 2).to_csv(d / "ok.csv", index=False)
    generate.make(1500, 3, drift=True, defects=True).to_csv(d / "bad.csv", index=False)
    ok = gate.run_gate(str(d / "ok.csv"), str(d / "train.csv"), str(CONTRACT), str(d / "r1"), str(d / "l.jsonl"))
    bad = gate.run_gate(str(d / "bad.csv"), str(d / "train.csv"), str(CONTRACT), str(d / "r2"), str(d / "l.jsonl"))
    assert ok["passed"] and not ok["block_reasons"]
    assert not bad["passed"] and bad["block_reasons"]
    events = [json.loads(x) for x in (d / "l.jsonl").read_text().splitlines()]
    assert [e["eventType"] for e in events] == ["START", "COMPLETE", "START", "FAIL"]


def test_lineage_event_shape():
    df = generate.make(10, 1)
    ev = lineage.run_event("START", "job", lineage.new_run_id(), [lineage.dataset("file", "x.csv", df)], [])
    assert ev["inputs"][0]["facets"]["schema"]["fields"][0]["name"] == "customer_id"
    with pytest.raises(AssertionError):
        lineage.run_event("BOGUS", "job", "id", [], [])


def test_cli_exit_codes(tmp_path):
    generate.make(1000, 1).to_csv(tmp_path / "ok.csv", index=False)
    generate.make(1000, 3, defects=True).to_csv(tmp_path / "bad.csv", index=False)
    env_cmd = [sys.executable, "-m", "dqlab.gate", "--contract", str(CONTRACT), "--out-dir", str(tmp_path / "o")]
    run = lambda f: subprocess.run(env_cmd + ["--data", str(tmp_path / f)], cwd=ROOT,
                                   env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"}).returncode
    assert run("ok.csv") == 0
    assert run("bad.csv") == 1
