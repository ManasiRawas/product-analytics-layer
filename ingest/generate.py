"""Synthetic product events with known behaviour, so the marts can be checked against it."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
START, WEEKS = pd.Timestamp("2026-04-06"), 30
NEW_ONBOARDING, AUTOMATION = pd.Timestamp("2026-08-03"), pd.Timestamp("2026-07-06")


def generate(users: int = 6000, seed: int = 21) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    day = np.sort((WEEKS * 7 - 1) * rng.beta(1.25, 1.0, users)).astype(int)                       # signups grow over time
    u = pd.DataFrame({"user_id": [f"U{i:05d}" for i in range(users)], "signup": START + pd.to_timedelta(day, unit="D") + pd.to_timedelta(rng.integers(6 * 3600, 22 * 3600, users), unit="s"),
                      "channel": rng.choice(["organic", "paid_search", "referral", "partner"], users, p=[0.4, 0.3, 0.2, 0.1]), "country": rng.choice(["IN", "US", "DE", "UK", "BR"], users, p=[0.28, 0.27, 0.17, 0.16, 0.12]),
                      "platform": rng.choice(["web", "ios", "android"], users, p=[0.62, 0.2, 0.18]), "company_size": rng.choice(["1-10", "11-50", "51-200", "200+"], users, p=[0.45, 0.3, 0.17, 0.08])})
    ev: list[tuple] = []
    end = START + pd.Timedelta(weeks=WEEKS)

    def add(uid, ts, name, props=None):
        if ts < end:
            ev.append((uid, ts, name, json.dumps(props or {})))

    for r in u.itertuples():
        better = r.signup >= NEW_ONBOARDING
        intent = rng.normal({"organic": 0.1, "paid_search": -0.45, "referral": 0.55, "partner": 0.2}[r.channel], 1)
        made = rng.random() < 1 / (1 + np.exp(-(0.55 + 0.8 * intent + 0.55 * better)))
        invited = made and rng.random() < 1 / (1 + np.exp(-(-0.55 + 0.7 * intent + 0.35 * better)))
        weekly_stay = 1 / (1 + np.exp(-(0.35 + 0.45 * intent + 0.75 * made + 0.9 * invited)))
        add(r.user_id, r.signup, "signed_up", {"platform": r.platform})
        add(r.user_id, r.signup + pd.Timedelta(seconds=2), "session_started", {"platform": r.platform})
        if made:
            t = r.signup + pd.Timedelta(minutes=float(rng.exponential(600 if not better else 240)))
            add(r.user_id, t, "project_created", {"template": str(rng.choice(["blank", "sprint", "launch"]))})
        if invited:
            add(r.user_id, r.signup + pd.Timedelta(hours=float(rng.uniform(1, 120))), "teammate_invited", {"role": str(rng.choice(["member", "guest"]))})
        alive, w, upgraded, power = True, 0, False, intent + 0.6 * invited > 0.9
        while True:
            week0 = r.signup + pd.Timedelta(weeks=w)
            if week0 >= end:
                break
            if w and alive and rng.random() > weekly_stay ** (1 / (1 + 0.35 * w)):                 # churn risk falls the longer someone stays
                alive = False
            elif not alive and rng.random() < 0.012:
                alive = True
            if alive:
                for d in rng.choice(7, min(7, 1 + rng.poisson(1.1 + 0.9 * invited + max(0, intent) * 0.5)), replace=False):
                    t = week0.normalize() + pd.Timedelta(days=int(d), seconds=int(rng.integers(7 * 3600, 21 * 3600)))
                    if t <= r.signup:
                        continue
                    add(r.user_id, t, "session_started", {"platform": r.platform})
                    for _ in range(rng.poisson(1.4 + 1.2 * made)):
                        t += pd.Timedelta(seconds=float(rng.exponential(140)))
                        name = str(rng.choice(["task_created", "task_completed", "comment_added", "file_uploaded"], p=[0.38, 0.32, 0.22, 0.08]))
                        add(r.user_id, t, name, {"size_kb": int(rng.integers(20, 9000))} if name == "file_uploaded" else {})
                    if t >= AUTOMATION and rng.random() < (0.07 if power else 0.012):
                        add(r.user_id, t + pd.Timedelta(seconds=30), "automation_created", {"trigger": str(rng.choice(["schedule", "status_change"]))})
                if made and not upgraded and w >= 1 and rng.random() < 0.012 + 0.035 * invited:
                    upgraded = True
                    plan = str(rng.choice(["team", "business"], p=[0.75, 0.25]))
                    add(r.user_id, week0 + pd.Timedelta(hours=12), "plan_upgraded", {"plan": plan, "mrr": {"team": 29, "business": 79}[plan]})
            w += 1
    e = pd.DataFrame(ev, columns=["user_id", "event_ts", "event_name", "properties"])
    e.insert(0, "event_id", [f"E{i:07d}" for i in range(len(e))])
    # faults: resent events, a misspelled event from an old app version, a missing property, and internal test accounts
    bad = e.sample(260, random_state=4)
    e.loc[bad.index[:160], "event_name"] = "taskCreated"
    f = e[e.event_name == "project_created"].sample(100, random_state=5)
    e.loc[f.index, "properties"] = "{}"
    e = pd.concat([e, e.sample(frac=0.01, random_state=6)])
    test = pd.DataFrame({"user_id": [f"QA{i}" for i in range(12)], "signup": START, "channel": "organic", "country": "IN", "platform": "web", "company_size": "1-10"})
    noise = pd.DataFrame({"event_id": [f"Q{i:05d}" for i in range(2400)], "user_id": np.tile(test.user_id, 200), "event_ts": START + pd.to_timedelta(rng.integers(0, WEEKS * 7 * 86400, 2400), unit="s"),
                          "event_name": "session_started", "properties": '{"platform": "web"}'})
    u = pd.concat([u, test], ignore_index=True)
    u["email"] = np.where(u.user_id.str.startswith("QA"), u.user_id.str.lower() + "@loopdesk.test", u.user_id.str.lower() + "@example.com")
    return pd.concat([e, noise]).sample(frac=1, random_state=7).reset_index(drop=True), u.rename(columns={"signup": "created_at"})


def main() -> None:
    DATA.mkdir(exist_ok=True)
    e, u = generate()
    e.to_parquet(DATA / "events.parquet", index=False)
    u.to_parquet(DATA / "users.parquet", index=False)
    print(f"{len(e):,} events, {len(u):,} users")


if __name__ == "__main__":
    main()
