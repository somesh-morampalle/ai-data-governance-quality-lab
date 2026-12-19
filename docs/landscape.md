# Landscape: real open-source projects for data quality and governance in ML

Each `dqlab` module in this repo is a small, readable re-implementation of a pattern these real projects use. Use this page to decide what to adopt in production versus what to learn from here.

> Maintenance status and licences change. Check each repo's recent commits, releases and licence before adopting it.

## 1. Data validation and quality checks

| Project | What it does | Pattern mirrored here |
|---|---|---|
| [Great Expectations](https://github.com/great-expectations/great_expectations) | Expectation suites, checkpoints, data docs | `contracts.validate` |
| [Soda Core](https://github.com/sodadata/soda-core) | YAML "checks" language (SodaCL) run against warehouses | YAML contract in `contracts/` |
| [Pandera](https://github.com/unionai-oss/pandera) | Typed DataFrame schemas for pandas, Polars, PySpark | dtype/range checks, fail-fast in code |
| [Deequ](https://github.com/awslabs/deequ) | "Unit tests for data" on Spark, metrics and anomaly detection | quality scores (completeness, uniqueness, validity) |
| [dbt tests](https://github.com/dbt-labs/dbt-core) | `not_null`, `unique`, `accepted_values`, `relationships` in the transform layer | the same four primitives |
| [Frictionless](https://github.com/frictionlessdata/frictionless-py) | Table Schema and data packages | schema as portable metadata |

## 2. Data contracts

| Project | Notes |
|---|---|
| [Open Data Contract Standard (Bitol)](https://github.com/bitol-io/open-data-contract-standard) | Vendor-neutral YAML spec: schema, quality, SLAs, ownership |
| [datacontract-cli](https://github.com/datacontract/datacontract-cli) | Lints contracts and tests them against real data sources |

`contracts/customers.yaml` is a simplified contract with `owner`, `classification` and `pii` fields. For production, align to ODCS.

## 3. Lineage, catalog and metadata

| Project | Role |
|---|---|
| [OpenLineage](https://github.com/OpenLineage/OpenLineage) | Open standard for run, job and dataset lineage events (used in `lineage.py`) |
| [Marquez](https://github.com/MarquezProject/marquez) | Reference OpenLineage backend |
| [DataHub](https://github.com/datahub-project/datahub) | Metadata platform: catalog, lineage, ownership, glossary |
| [OpenMetadata](https://github.com/open-metadata/OpenMetadata) | Catalog, lineage, built-in data quality tests, governance workflows |
| [Apache Atlas](https://github.com/apache/atlas) | Hadoop-era governance and classification |
| [Amundsen](https://github.com/amundsen-io/amundsen) | Search-first data discovery (check activity level) |

## 4. ML monitoring and drift

| Project | Role |
|---|---|
| [Evidently](https://github.com/evidentlyai/evidently) | Drift, data quality and model performance reports (PSI, KS, and more) |
| [NannyML](https://github.com/NannyML/nannyml) | Performance estimation without labels, drift detection |
| [whylogs](https://github.com/whylabs/whylogs) | Lightweight statistical profiles of data (check current maintenance) |
| [Deepchecks](https://github.com/deepchecks/deepchecks) | Test suites for data and models |
| [Cleanlab](https://github.com/cleanlab/cleanlab) | Finds label errors and outliers in training data |

## 5. MLOps: versioning, tracking, features

| Project | Role |
|---|---|
| [MLflow](https://github.com/mlflow/mlflow) | Experiment tracking, model registry, model lineage |
| [DVC](https://github.com/iterative/dvc) | Git-style versioning of datasets and pipelines |
| [lakeFS](https://github.com/treeverse/lakeFS) | Git-like branches over object storage: validate on a branch, merge on pass |
| [Feast](https://github.com/feast-dev/feast) | Feature store: consistent training and serving features |

## 6. Access control, privacy and documentation

| Project | Role |
|---|---|
| [Open Policy Agent](https://github.com/open-policy-agent/opa) | Policy-as-code for access decisions |
| [Apache Ranger](https://github.com/apache/ranger) | Fine-grained access policies on data platforms |
| [Microsoft Presidio](https://github.com/microsoft/presidio) | PII detection and anonymisation |
| [Model Card Toolkit](https://github.com/tensorflow/model-card-toolkit) | Structured model documentation |

## Suggested adoption order

1. **Contracts and validation at ingestion** (Pandera / GX / Soda / dbt tests).
2. **Versioning**: DVC or lakeFS, plus the MLflow registry.
3. **Lineage**: emit OpenLineage events, then pick DataHub or OpenMetadata as the catalog.
4. **Monitoring**: Evidently or NannyML on serving data against a training reference.
5. **Policy**: PII tagging, access policy-as-code, model and dataset cards.
