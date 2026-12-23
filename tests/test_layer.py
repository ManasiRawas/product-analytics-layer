import json

import duckdb
import pandas as pd
import pytest

import build
from ingest import generate, validate


@pytest.fixture(scope="session")
def con():
    if not build.DB.exists():
        build.main()
    with duckdb.connect(str(build.DB), read_only=True) as c:
        yield c


def test_tracking_plan_catches_each_kind_of_problem():
    t = pd.Timestamp("2026-08-01")
    assert validate.problem("task_created", "{}", t) is None
    assert "unknown" in validate.problem("taskCreated", "{}", t)
    assert "template" in validate.problem("project_created", "{}", t)
    assert "launch" in validate.problem("automation_created", '{"trigger": "x"}', pd.Timestamp("2026-05-01"))


def test_resent_events_and_test_accounts_are_gone(con):
    n, d = con.execute("SELECT SUM(events), COUNT(DISTINCT session_id) FROM fct_sessions").fetchall()[0]
    raw = pd.read_parquet(generate.DATA / "events_valid.parquet")
    clean = raw[~raw.user_id.str.startswith("QA")].drop_duplicates("event_id")
    assert n == len(clean) and d > 0


def test_sessions_match_an_independent_calculation(con):
    raw = pd.read_parquet(generate.DATA / "events_valid.parquet")
    e = raw[~raw.user_id.str.startswith("QA")].drop_duplicates("event_id").sort_values(["user_id", "event_ts"])
    gap = e.groupby("user_id").event_ts.diff()
    assert int((gap.isna() | (gap > pd.Timedelta(minutes=30))).sum()) == con.execute("SELECT COUNT(*) FROM fct_sessions").fetchall()[0][0]


def test_metrics_layer_agrees_with_the_mart(con):
    """The governed metric and a direct count must give the same number."""
    m = pd.read_parquet(build.OUT / "metrics.parquet")
    got = m[(m.metric == "activation_rate") & (m.dimension == "Channel")].set_index("value_of").value
    want = con.execute("SELECT channel, AVG(is_activated::INT) AS r FROM dim_users WHERE had_full_window GROUP BY 1").df().set_index("channel").r
    assert (got - want).abs().max() < 1e-6
    wau = m[(m.metric == "active_users") & (m.dimension == "Week")].assign(w=lambda d: pd.to_datetime(d.value_of)).set_index("w").value
    g = con.execute("SELECT week, active_users FROM mart_growth_accounting").df().set_index("week").active_users
    g.index = pd.to_datetime(g.index)
    assert (wau.reindex(g.index) == g).all()


def test_known_behaviour_shows_up(con):
    s = con.execute("SELECT * FROM mart_early_signals").df().set_index("signal")
    assert (s.retention_with > s.retention_without).all()
    before, after = con.execute("SELECT AVG(is_activated::INT) FILTER (WHERE signed_up_at < '2026-08-03'), AVG(is_activated::INT) FILTER (WHERE signed_up_at >= '2026-08-03') FROM dim_users WHERE had_full_window").fetchall()[0]
    assert after > before + 0.04


def test_incomplete_cohort_weeks_are_hidden(con):
    last = con.execute("SELECT MAX(signup_week + 7 * (week_n + 1)::INT) FROM mart_retention").fetchall()[0][0]
    assert str(last)[:10] <= "2026-11-08"
    json.loads((build.OUT / "catalog.json").read_text())
