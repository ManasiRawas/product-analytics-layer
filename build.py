"""Events -> tracking-plan check -> dbt build and tests -> metric queries -> files for the dashboard.   python build.py"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import duckdb
import pandas as pd
import yaml

from ingest import generate, validate

ROOT = Path(__file__).parent
DBT, OUT, DB = ROOT / "dbt", ROOT / "output", ROOT / "product.duckdb"
ENV = {**os.environ, "DBT_PROFILES_DIR": ".", "PA_DB": str(DB)}
MARTS = ["dim_users", "mart_retention", "mart_growth_accounting", "mart_feature_adoption", "mart_early_signals"]
DIMENSIONS = {"Week": "metric_time__week", "Channel": "user__channel", "Country": "user__country", "Platform": "user__platform", "Company size": "user__company_size"}


def sh(*cmd: str) -> None:
    subprocess.run(cmd, cwd=DBT, env=ENV, check=True)


def metric(names: list[str], by: str) -> pd.DataFrame:
    """Ask the metrics layer. Every number on the dashboard's metric page comes from here, never from hand-written SQL."""
    tmp = OUT / "_q.csv"
    sh("mf", "query", "--metrics", ",".join(names), "--group-by", by, "--csv", str(tmp))
    df = pd.read_csv(tmp)
    tmp.unlink()
    return df


def main() -> None:
    OUT.mkdir(exist_ok=True)
    generate.main()
    validate.main()
    sh("dbt", "build")
    catalog = yaml.safe_load((DBT / "models" / "semantic" / "_semantic.yml").read_text())["metrics"]
    names = [m["name"] for m in catalog]
    grid = []
    for label, dim in DIMENSIONS.items():
        q = metric(names, dim).rename(columns={dim: "value_of"}).melt("value_of", var_name="metric", value_name="value").assign(dimension=label)
        grid.append(q.astype({"value_of": str}))
    pd.concat(grid, ignore_index=True).dropna(subset=["value"]).to_parquet(OUT / "metrics.parquet", index=False)
    with duckdb.connect(str(DB), read_only=True) as con:
        for m in MARTS:
            con.execute(f"COPY {m} TO '{OUT / m}.parquet' (FORMAT parquet)")
    bad = pd.read_parquet(generate.DATA / "events_rejected.parquet")
    bad.reason.value_counts().rename_axis("reason").reset_index(name="events").to_parquet(OUT / "rejected.parquet", index=False)
    total = len(pd.read_parquet(generate.DATA / "events.parquet", columns=["event_id"]))
    (OUT / "catalog.json").write_text(json.dumps({"metrics": catalog, "events_received": total, "events_rejected": len(bad)}, indent=2))


if __name__ == "__main__":
    main()
