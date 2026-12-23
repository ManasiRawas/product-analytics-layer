"""Product analytics dashboard.   streamlit run app.py"""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui import AQUA, BLUE, MUTED, NEUTRAL, ORANGE, SERIES, header, show, style

OUT = Path(__file__).parent / "output"
RELEASE = pd.Timestamp("2026-08-03")
st.set_page_config(page_title="Product Analytics Layer", page_icon="📈", layout="wide")
header("Product Analytics Layer", "Growth, activation, retention and adoption from raw product events, with one definition per metric. Fictional SaaS product, simulated events.", "product-analytics-layer")
load = st.cache_data(lambda n: pd.read_parquet(OUT / f"{n}.parquet"))
C = json.loads((OUT / "catalog.json").read_text())
M = load("metrics")
growth, act, ret, feat, met = st.tabs(["Growth", "Activation", "Retention", "Features", "Metrics"])

with growth:
    g = load("mart_growth_accounting").sort_values("week")
    a, b = g.iloc[-1], g.iloc[-5]
    m = st.columns(4)
    m[0].metric("Weekly active users", f"{a.active_users:,.0f}", f"{a.active_users / b.active_users - 1:+.1%} in 4 weeks")
    m[1].metric("New this week", f"{a.new_users:,.0f}")
    m[2].metric("Came back", f"{a.resurrected_users:,.0f}")
    m[3].metric("Quick ratio", f"{a.quick_ratio:.2f}", "gained ÷ lost users", delta_color="off", delta_arrow="off")
    f = go.Figure([go.Bar(name="Retained", x=g.week, y=g.retained_users, marker_color=BLUE), go.Bar(name="Came back", x=g.week, y=g.resurrected_users, marker_color=AQUA),
                   go.Bar(name="New", x=g.week, y=g.new_users, marker_color=ORANGE), go.Bar(name="Churned", x=g.week, y=-g.churned_users, marker_color=NEUTRAL)])
    f.update_traces(marker_line=dict(color="white", width=1), hovertemplate="%{y:,.0f}")
    f.update_layout(barmode="relative", title="Weekly active users: who they are, and who left", hovermode="x unified")
    show(style(f, 400))

with act:
    u = load("dim_users")
    e = u[u.had_full_window]
    ch = st.multiselect("Channel", sorted(u.channel.unique()))
    if ch:
        e = e[e.channel.isin(ch)]
    steps = {"Signed up": len(e), "Created a project": int(e.made_project.sum()), "...and finished a task (activated)": int(e.is_activated.sum()), "...and invited a teammate": int((e.is_activated & e.invited_teammate).sum())}
    l, r = st.columns(2)
    with l:
        v = list(steps.values())
        f = go.Figure(go.Bar(x=v, y=list(steps), orientation="h", width=0.55, marker=dict(color=BLUE, cornerradius=4), text=[f"{x:,} · {x / v[0]:.0%}" for x in v], textposition="outside", hoverinfo="skip"))
        f.update_layout(title="First 7 days after signup")
        f.update_yaxes(autorange="reversed")
        f.update_xaxes(visible=False, range=[0, v[0] * 1.25])
        show(style(f, 320, legend=False))
    with r:
        w = e.groupby("signup_week").is_activated.mean().reset_index()
        f = go.Figure(go.Scatter(x=w.signup_week, y=w.is_activated, line=dict(color=BLUE, width=2), hovertemplate="%{x|%d %b}: %{y:.0%}<extra></extra>"))
        f.add_vline(x=RELEASE, line_dash="dot", line_color=MUTED)
        f.add_annotation(x=RELEASE, y=1, yref="paper", yanchor="bottom", text="new onboarding", showarrow=False, font=dict(color=MUTED, size=12))
        f.update_layout(title="Activation rate by signup week")
        f.update_yaxes(tickformat=".0%", rangemode="tozero")
        show(style(f, 320, legend=False))
    new = pd.to_datetime(e.signed_up_at) >= RELEASE
    st.markdown(f"Activation was **{e[~new].is_activated.mean():.0%}** before the new onboarding and **{e[new].is_activated.mean():.0%}** after. "
                "This is a before/after comparison, so other changes may explain part of it. An A/B test would settle it.")
    s = load("mart_early_signals")
    names = {"made_project": "Created a project", "finished_task": "Finished a task", "invited_teammate": "Invited a teammate", "active_3_days": "Active on 3+ days"}
    s = s.assign(n=s.signal.map(names)).sort_values("retention_with")
    f = go.Figure([go.Bar(name="Did it in week 1", x=s.n, y=s.retention_with, marker=dict(color=BLUE, cornerradius=4), hovertemplate="%{y:.0%}"),
                   go.Bar(name="Did not", x=s.n, y=s.retention_without, marker=dict(color=NEUTRAL, cornerradius=4), hovertemplate="%{y:.0%}")])
    f.update_layout(title="Still active in week 4, by first-week behaviour", bargap=0.35, bargroupgap=0.08)
    f.update_yaxes(tickformat=".0%")
    show(style(f, 320))
    st.caption("Correlation, not cause: keen users do more and also stay longer. Use this to pick what to test next.")

with ret:
    r = load("mart_retention")
    p = r.pivot(index="signup_week", columns="week_n", values="retention").sort_index(ascending=False)
    size = r.groupby("signup_week").cohort_size.first()
    f = go.Figure(go.Heatmap(z=p.values, x=[f"W{c}" for c in p.columns], y=[f"{pd.Timestamp(i):%d %b} ({size[i]})" for i in p.index], colorscale=[[0, "#eef4fc"], [1, "#1a56a0"]], zmin=0.2, zmax=0.85,
                             xgap=2, ygap=2, texttemplate="%{z:.0%}", textfont_size=10, hovertemplate="%{y} · %{x}: %{z:.0%}<extra></extra>", showscale=False))
    f.update_layout(title="Share of each signup week still active (cohort size in brackets)")
    f.update_yaxes(autorange="reversed", type="category")
    f.update_xaxes(side="top")
    f = style(f, 760, legend=False)
    f.update_layout(margin_t=80)
    show(f)
    st.caption("Blank cells are weeks that part of the cohort has not reached yet. Leaving them blank avoids a false drop at the edge.")

with feat:
    a = load("mart_feature_adoption").sort_values("week")
    label = lambda s: s.replace("_", " ").capitalize()
    pick = st.multiselect("Features (up to 4)", sorted(a.feature.unique()), ["task_created", "comment_added", "file_uploaded", "automation_created"], format_func=label, max_selections=4)
    order = sorted(a.feature.unique())
    f = go.Figure([go.Scatter(name=label(k), x=d.week, y=d.adoption, line=dict(color=SERIES[order.index(k) % 8], width=2), hovertemplate="%{y:.1%}") for k in pick for d in [a[a.feature == k]]])
    f.update_layout(title="Share of weekly active users who used it", hovermode="x unified")
    f.update_yaxes(tickformat=".0%", rangemode="tozero")
    show(style(f, 380))
    last = a[a.week == a[a.feature == "task_created"].week.max()].sort_values("adoption", ascending=False)
    st.dataframe(last.assign(feature=last.feature.map(label), per_user=(last.uses / last.users).round(1))[["feature", "users", "adoption", "per_user"]], hide_index=True, width="stretch",
                 column_config={"adoption": st.column_config.ProgressColumn("Adoption, latest week", format="percent"), "per_user": "Uses per user"})

with met:
    st.markdown("Each metric is defined once in the dbt semantic layer. Every number on this page was produced by MetricFlow from that definition.")
    names = {m["name"]: m for m in C["metrics"]}
    c = st.columns(2)
    k = c[0].selectbox("Metric", list(names), format_func=lambda x: names[x]["label"], index=list(names).index("activation_rate"))
    by = c[1].selectbox("By", list(M.dimension.unique()), index=1)
    if names[k].get("description"):
        st.info(names[k]["description"])
    d = M[(M.metric == k) & (M.dimension == by)]
    pct = k.endswith("_rate")
    if by == "Week":
        d = d.assign(value_of=pd.to_datetime(d.value_of)).sort_values("value_of")
        d = d[d.value_of < pd.Timestamp("2026-11-02")]
        f = go.Figure(go.Scatter(x=d.value_of, y=d.value, line=dict(color=BLUE, width=2)))
    else:
        d = d.sort_values("value", ascending=False)
        f = go.Figure(go.Bar(x=d.value_of, y=d.value, width=0.5, marker=dict(color=BLUE, cornerradius=4), text=[f"{x:.1%}" if pct else f"{x:,.1f}" if x < 100 else f"{x:,.0f}" for x in d.value], textposition="outside"))
    f.update_traces(hovertemplate="%{y:.1%}<extra></extra>" if pct else "%{y:,.1f}<extra></extra>")
    f.update_layout(title=f"{names[k]['label']} by {by.lower()}")
    f.update_yaxes(tickformat=".0%" if pct else ",", rangemode="tozero")
    show(style(f, 360, legend=False))
    with st.expander("Definition"):
        st.code(json.dumps(names[k], indent=2), language="json")
    st.markdown(f"**Tracking quality:** {C['events_received']:,} events received, {C['events_rejected']:,} rejected by the tracking plan.")
    st.dataframe(load("rejected"), hide_index=True)
