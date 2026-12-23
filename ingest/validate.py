"""Checks events against the tracking plan. Bad events are set aside with a reason; the build stops if too many fail."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml

from .generate import DATA

PLAN = yaml.safe_load((Path(__file__).parent / "tracking_plan.yaml").read_text())["events"]
MAX_BAD_SHARE = 0.01


def problem(name: str, props: str, ts: pd.Timestamp) -> str | None:
    spec = PLAN.get(name)
    if spec is None:
        return f"unknown event: {name}"
    missing = [k for k in spec["required"] if k not in json.loads(props)]
    if missing:
        return f"missing property: {', '.join(missing)}"
    if "since" in spec and ts < pd.Timestamp(spec["since"]):
        return "event sent before launch"
    return None


def validate(e: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    why = pd.Series([problem(*r) for r in zip(e.event_name, e.properties, e.event_ts)], index=e.index, dtype="object")
    return e[why.isna()], e[why.notna()].assign(reason=why[why.notna()])


def main() -> None:
    ok, bad = validate(pd.read_parquet(DATA / "events.parquet"))
    ok.to_parquet(DATA / "events_valid.parquet", index=False)
    bad.to_parquet(DATA / "events_rejected.parquet", index=False)
    share = len(bad) / (len(ok) + len(bad))
    print(f"{len(ok):,} valid, {len(bad):,} rejected ({share:.2%})")
    if share > MAX_BAD_SHARE:
        raise SystemExit("Too many events break the tracking plan. Fix the app before publishing metrics.")


if __name__ == "__main__":
    main()
