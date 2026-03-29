"""
1_Overview.py — Account-level KPIs and engagement trends.
"""

import streamlit as st
from src.metrics import kpi_summary, monthly_totals
from src.charts import (
    engagement_over_time,
    monthly_interactions_bar,
    interaction_breakdown_pie,
    views_vs_engagement_scatter,
)

st.set_page_config(page_title="Overview", page_icon="📈", layout="wide")

# ── Guard ──────────────────────────────────────────────────────────────────────
if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df

st.title("Overview")
st.markdown("Your account's headline numbers and engagement trends at a glance.")

# ── KPI Cards ──────────────────────────────────────────────────────────────────
kpis = kpi_summary(df)

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("Total Posts", kpis["total_posts"])
with col2:
    st.metric("Total Interactions", f"{kpis['total_interactions']:,}")
with col3:
    er = kpis["avg_engagement_rate"]
    st.metric(
        "Avg Engagement Rate",
        f"{er:.2f}%" if er is not None else "N/A (no views)",
        help="(likes + comments + shares + saves) / views × 100",
    )
with col4:
    best = kpis["best_engagement_rate"]
    st.metric(
        "Best ER",
        f"{best:.2f}%" if best is not None else "N/A",
        help=f"Post: {kpis['best_post_id']}",
    )
with col5:
    st.metric("Top Hashtag", kpis["most_used_hashtag"])

st.divider()

# ── Engagement over time ───────────────────────────────────────────────────────
if df["engagement_rate"].notna().any():
    st.plotly_chart(engagement_over_time(df), use_container_width=True)
else:
    st.info(
        "Engagement rate chart requires 'views' data. "
        "Showing total interactions instead."
    )
    import plotly.express as px
    plot_df = df.sort_values("post_date")
    fig = px.line(
        plot_df,
        x="post_date",
        y="total_interactions",
        hover_data={"caption": True},
        title="Total Interactions Over Time",
    )
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── Monthly bar + interaction breakdown ───────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.plotly_chart(monthly_interactions_bar(df), use_container_width=True)

with col_right:
    st.plotly_chart(interaction_breakdown_pie(df), use_container_width=True)

st.divider()

# ── Views vs engagement scatter ───────────────────────────────────────────────
if df["views"].sum() > 0:
    st.plotly_chart(views_vs_engagement_scatter(df), use_container_width=True)
    st.caption(
        "Bubble size = saves. Posts in the top-left (high ER, lower views) are "
        "hidden gems — they resonate deeply with viewers who do see them."
    )
else:
    st.info(
        "Add a 'views' column to your posts CSV to unlock the Views vs Engagement scatter chart."
    )
