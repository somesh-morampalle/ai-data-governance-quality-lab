# AI Data Governance and Quality Lab

**Stop bad data before it reaches your model.** A small, tested Python toolkit that checks every data batch against a versioned contract, measures drift against the training data, records lineage, and blocks the pipeline when something is wrong.

[![ci](https://github.com/somesh-morampalle/ai-data-governance-quality-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/somesh-morampalle/ai-data-governance-quality-lab/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Data: synthetic](https://img.shields.io/badge/data-100%25%20synthetic-lightgrey)
![Runs offline](https://img.shields.io/badge/runs-offline-informational)

## Why this matters

Many ML failures in production start in the data, not the model: a renamed column, a new country code, a broken join that duplicates keys, or customers who quietly start behaving differently. These rarely crash a pipeline. They just make the model wrong.

This lab shows, in about 320 lines of readable Python, the four controls that catch those problems early. Each one re-implements a pattern from a widely used open-source tool, so once you understand it here you can adopt the real thing:

| Control | What it catches | Pattern from |
|---|---|---|
| **Data contract** | Missing columns, wrong types, nulls, duplicate keys, invalid values | Great Expectations, Soda, Pandera, dbt tests |
| **Drift monitor** | Serving data that no longer looks like the training data (PSI and KS test) | Evidently, NannyML |
| **Lineage events** | Which run read which dataset, with schema and quality attached | OpenLineage, Marquez, DataHub |
| **CI quality gate** | Bad data merged or shipped without anyone noticing | dbt CI, GX checkpoints, lakeFS hooks |

## How it works

```mermaid
flowchart LR
    C["Data contract (YAML)<br/>owner, PII tags, rules"] --> V["Validate<br/>types, nulls, keys, ranges"]
    B["New data batch"] --> V
    R["Training reference"] --> D["Drift check<br/>PSI + KS per feature"]
    B --> D
    V --> G{"Quality gate"}
    D --> G
    G -- "pass: exit 0" --> T["Train or score"]
    G -- "block: exit 1" --> X["Stop and report"]
    G -.-> L["OpenLineage events<br/>START, COMPLETE / FAIL"]
    G -.-> Q["quality_report.json"]
```

## Quick start

```bash
pip install -r requirements.txt && make test && make demo
```

`make test` runs the 9 tests. `make demo` generates synthetic data, then runs the gate twice: once on a healthy batch and once on a deliberately broken one.

## What the demo shows

Real output from the CI run (`make demo`):

```text
$ make gate-ok      # healthy batch
dataset=customers passed=True scores={'completeness': 1.0, 'uniqueness': 1.0, 'validity': 1.0, 'overall': 1.0}

$ make gate-bad     # broken batch, exit code 1
dataset=customers passed=False scores={'completeness': 0.9973, 'uniqueness': 0.9995, 'validity': 0.9939, 'overall': 0.9969}
  BLOCKED: customer_id: unique (1/2000)
  BLOCKED: email: regex (15/2000)
  BLOCKED: age: not_null (53/2000)
  BLOCKED: country: allowed_values (53/2000)
  BLOCKED: monthly_spend: min>=0 (54/2000)
  BLOCKED: drift: ['age', 'country', 'plan', 'monthly_spend'] (share 0.667)
```

Notice that the broken batch still scores 99.7% overall. Averages hide problems: one duplicate key or 54 negative payments is enough to corrupt a model, which is why the gate blocks on individual rule failures instead of on a score threshold.

The broken batch is built in `data/generate.py` with known defects (a duplicate key, invalid emails, missing ages, an unknown country code, negative spend) and a shifted customer mix, so you can see exactly what each check catches. Identifier and PII columns are left out of drift checks automatically, because the contract marks them.

Every run also writes `reports/*/quality_report.json` and appends OpenLineage-style events to `reports/lineage.jsonl`.

## What's inside

| Path | Content |
|---|---|
| `src/dqlab/contracts.py` | Contract loading, validation, quality scores |
| `src/dqlab/drift.py` | PSI and KS drift detection |
| `src/dqlab/lineage.py` | OpenLineage-style run events |
| `src/dqlab/gate.py` | Command-line quality gate for CI and orchestrators |
| `contracts/customers.yaml` | Example contract with owner, classification and PII tags |
| `projects/01...04` | Guided walkthroughs with exercises |
| `docs/landscape.md` | Map of about 27 real open-source projects by category, with an adoption order |
| `docs/governance-framework.md` | Roles, controls, severity policy, incident flow |
| `templates/` | Dataset card and model card |
| `.github/workflows/ci.yml` | Tests, plus a gate job that must pass good data and block bad data |

## Guided projects

1. [Data contracts and validation](projects/01-data-contracts/)
2. [Drift monitoring](projects/02-drift-monitoring/)
3. [Lineage with OpenLineage](projects/03-lineage-openlineage/)
4. [Quality gate in CI](projects/04-ci-quality-gate/)

Each one has a "run it" section and three exercises, such as adding a cross-column rule or posting the gate result as a pull request comment.

## Use the gate in your own pipeline

```bash
PYTHONPATH=src python -m dqlab.gate \
  --data path/to/new_batch.csv \
  --reference path/to/training_data.csv \
  --contract contracts/customers.yaml
```

Exit code `0` means the batch passed and `1` means it was blocked, so it drops into GitHub Actions, Airflow, Dagster or Prefect as a single step. The demo reader expects the `signup_date` and `last_updated` columns of the example dataset; adapt `gate.py` and the contract for your own schema.

## Scope and honesty

- All data is synthetic, generated by `data/generate.py`. No real personal data is included, and the example emails use the reserved `example.com` domain.
- These modules are for learning and prototyping. For production, use the maintained projects in [docs/landscape.md](docs/landscape.md).
- Third-party projects are linked, not vendored. Check their licences and maintenance status before adopting them.

## Contributing

Add a project under `projects/`, keep it runnable offline, and include a test.

Licence: MIT.
