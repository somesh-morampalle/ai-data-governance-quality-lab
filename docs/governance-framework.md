# Governance framework for ML data

A lightweight operating model you can apply on top of the code in this repo.

## Roles

| Role | Accountable for |
|---|---|
| Data owner | Business meaning, classification, who may access the dataset |
| Data steward | Contract content, quality thresholds, triaging violations |
| Platform engineer | Gate tooling, lineage emission, CI wiring |
| ML engineer | Reference datasets, drift thresholds, dataset and model cards |

## Controls and where they live

| Control | Mechanism | Location |
|---|---|---|
| Schema and value rules | Versioned YAML contract | `contracts/*.yaml` |
| Blocking bad data | Quality gate with non-zero exit | `dqlab.gate`, CI workflow |
| Quality measurement | Completeness, uniqueness, validity scores | `contracts.quality_scores` |
| Drift detection | PSI and KS vs a training reference | `dqlab.drift` |
| Traceability | OpenLineage events per run | `dqlab.lineage` |
| PII handling | `pii: true` columns, excluded from monitoring, flagged in the contract | contract plus gate |
| Documentation | Dataset card and model card | `templates/` |

## Severity policy

- **error**: blocks the pipeline. Use for broken keys, impossible values, missing columns.
- **warn**: reported, not blocking. Use for freshness or soft thresholds you are still calibrating.
- Contract changes follow semver: removing or tightening a rule is a **major** change and needs consumer sign-off.

## Incident flow

1. Gate fails, run emits a `FAIL` lineage event and `quality_report.json`.
2. Steward triages: upstream defect, contract too strict, or real-world shift.
3. Fix upstream, or amend the contract by pull request. Never bypass the gate.
4. Record the outcome in the dataset card changelog.

## Metrics to track

- Gate pass rate and mean time to resolve a block
- Share of datasets with an owner and a contract
- Share of models with a card and a registered training dataset version
- Drifted-feature share per model, per week
