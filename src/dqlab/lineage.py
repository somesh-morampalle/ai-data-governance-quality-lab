"""Emit OpenLineage-style run events (https://openlineage.io) as JSON lines.

Real deployments send these to Marquez, DataHub or OpenMetadata over HTTP.
Here they are written to a file so the repo runs offline; swap `emit` for an
HTTP POST to `<backend>/api/v1/lineage` to go live.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

PRODUCER = "https://github.com/somesh-morampalle/ai-data-governance-quality-lab"
RUN_EVENT_SCHEMA = "https://openlineage.io/spec/2-0-2/OpenLineage.json#/$defs/RunEvent"
SCHEMA_FACET = "https://openlineage.io/spec/facets/1-1-1/SchemaDatasetFacet.json"
DQ_FACET = "https://openlineage.io/spec/facets/1-0-0/DataQualityMetricsInputDatasetFacet.json"


def dataset(namespace: str, name: str, df: pd.DataFrame | None = None, quality: dict | None = None) -> dict:
    ds: dict = {"namespace": namespace, "name": name, "facets": {}}
    if df is not None:
        ds["facets"]["schema"] = {
            "_producer": PRODUCER, "_schemaURL": SCHEMA_FACET,
            "fields": [{"name": c, "type": str(t)} for c, t in df.dtypes.items()],
        }
        ds["facets"]["dataQualityMetrics"] = {
            "_producer": PRODUCER, "_schemaURL": DQ_FACET,
            "rowCount": int(len(df)),
            "columnMetrics": {c: {"nullCount": int(df[c].isna().sum())} for c in df.columns},
        }
    if quality:
        ds["facets"]["dqlab_scores"] = {"_producer": PRODUCER, "_schemaURL": PRODUCER + "/scores", **quality}
    return ds


def run_event(event_type: str, job: str, run_id: str, inputs: list[dict], outputs: list[dict],
              namespace: str = "dqlab") -> dict:
    assert event_type in {"START", "COMPLETE", "FAIL", "ABORT"}
    return {
        "eventType": event_type,
        "eventTime": datetime.now(timezone.utc).isoformat(),
        "run": {"runId": run_id},
        "job": {"namespace": namespace, "name": job},
        "inputs": inputs, "outputs": outputs,
        "producer": PRODUCER, "schemaURL": RUN_EVENT_SCHEMA,
    }


def emit(event: dict, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event) + "\n")


def new_run_id() -> str:
    return str(uuid.uuid4())
