# 03 · Lineage with OpenLineage events

**Modeled on:** OpenLineage, Marquez, DataHub, OpenMetadata.

**Idea:** every pipeline run emits a START and COMPLETE/FAIL event naming its input and output datasets, with schema and quality facets attached.

## Run it
```bash
make demo
cat reports/lineage.jsonl | python -m json.tool --json-lines | head -60
```

## Going live
Replace `lineage.emit` with an HTTP POST to a Marquez, DataHub or OpenMetadata endpoint. Or use the official `openlineage-python` client and keep this module as a teaching reference.

## Exercises
1. Add a second job, `train_model`, whose input is the validated dataset and whose output is an MLflow model URI.
2. Query the JSONL to answer: which runs touched `customers_train.csv` before the model was trained?
3. Add a column-level lineage facet.
