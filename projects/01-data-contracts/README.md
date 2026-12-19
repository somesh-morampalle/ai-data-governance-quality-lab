# 01 · Data contracts and validation

**Modeled on:** Great Expectations, Soda Core, Pandera, dbt tests, Open Data Contract Standard.

**Idea:** the rules for a dataset live in a versioned YAML file owned by a named person, and code enforces them at ingestion.

## Run it
```bash
make data
PYTHONPATH=src python -m dqlab.gate --data data/customers_serving_bad.csv --contract contracts/customers.yaml
```
You should see five blocking violations (duplicate key, bad email, nulls, unknown country, negative spend).

## Code to read
- `contracts/customers.yaml`: the contract
- `src/dqlab/contracts.py`: `validate()` and `quality_scores()`

## Exercises
1. Add a rule: `monthly_spend` must be 0 when `plan == free` (a cross-column rule).
2. Add a `relationships` check (foreign key) against a second table.
3. Export the contract to ODCS format or to a Pandera `DataFrameSchema`.
