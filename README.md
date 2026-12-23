# Product analytics layer

**[Open the live app](https://manasi-growth-analytics.streamlit.app)** · [![CI](https://github.com/ManasiRawas/product-analytics-layer/actions/workflows/ci.yml/badge.svg)](https://github.com/ManasiRawas/product-analytics-layer/actions/workflows/ci.yml)

**Raw product events to trusted growth, activation, retention and adoption metrics.** A tracking plan, dbt models and a dbt semantic layer (MetricFlow), so every metric has one definition.

![growth](docs/growth.png)

## What is inside

| Layer | What it does |
|---|---|
| **Tracking plan** | `ingest/tracking_plan.yaml` is the contract with the app team. Unknown events and missing properties are set aside with a reason. The build stops if over 1% fail |
| **Staging** | Removes resent events and internal test accounts |
| **Intermediate** | Sessions from a 30-minute gap rule, first actions per user |
| **Marts** | Users, sessions, weekly cohorts, growth accounting, feature adoption, early signals of retention |
| **Semantic layer** | 9 metrics, sliceable by channel, country, platform, company size and time |

```bash
mf query --metrics activation_rate,signups --group-by user__channel
```

## Findings in the demo data

- **Activation went from 51% to 58%** after the new onboarding. This is a before/after comparison, so the app says a test is needed.
- **Users who invite a teammate in week 1** are active in week 4 at 82%, against 41% for the rest. That is correlation, and the app says so.
- **Paid search activates worst** (49%), partners best (60%).

![retention](docs/retention.png)

## Details that keep metrics honest

- Users younger than 7 days are left out of the activation rate. Otherwise the latest week always looks bad.
- Cohort cells stay blank until the whole cohort has reached that week.
- Growth accounting must balance: active = new + retained + resurrected, and last week's users are either retained or churned. A dbt test checks it.
- A Python test recomputes sessions independently, and another checks the semantic layer against the mart.

## Run it

```bash
pip install -r requirements-dev.txt      # Python 3.12
python build.py                          # events -> checks -> dbt build -> metric queries
streamlit run app.py
pytest -q
```

**Limits:** fictional product with 6,000 simulated users and 410,000 events. DuckDB is the warehouse. The models use a few DuckDB functions (`qualify` is portable, `range`, `//` and `unnest` are not), so moving to Snowflake or BigQuery needs small edits.

---
Built by **Manasi Rawas** · [LinkedIn](https://linkedin.com/in/manasi-rawas-analytics) · [GitHub](https://github.com/ManasiRawas)
