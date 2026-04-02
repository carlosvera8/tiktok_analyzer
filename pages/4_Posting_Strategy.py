"""
4_Posting_Strategy.py — Day/time heatmap and optimal posting window analysis.
"""

import streamlit as st
import pandas as pd

from src.metrics import posting_heatmap_data, best_posting_windows, monthly_totals
from src.charts import posting_heatmap, day_of_week_bar, hour_of_day_bar

st.set_page_config(page_title="Posting Strategy", page_icon="🕐", layout="wide")

if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df

st.title("Posting Strategy")
st.markdown(
    "Find the days and times when your content gets the most likes and saves. "
    "The heatmap is your single most actionable chart."
)

# ── Best posting windows ───────────────────────────────────────────────────────
windows = best_posting_windows(df, top_n=3)
if windows:
    st.subheader("Your Best Posting Windows")
    cols = st.columns(len(windows))
    for col, w in zip(cols, windows):
        col.metric(
            f"{w['day']} at {w['hour_display']}",
            f"{w['avg_interactions']:.1f} avg interactions",
            help="Average likes + saves for posts at this day/time",
        )
    st.caption(
        "Computed from your actual post history. "
        "The more posts you have at a given time slot, the more reliable these numbers are."
    )
    st.divider()

# ── Heatmap ────────────────────────────────────────────────────────────────────
st.subheader("Interactions Heatmap: Day × Hour")
pivot = posting_heatmap_data(df)
if not pivot.empty:
    st.plotly_chart(posting_heatmap(pivot), use_container_width=True)
    st.caption("Darker = more likes + saves on average. Blank cells = no posts at that time yet.")
else:
    st.info("Not enough data to build the heatmap.")

st.divider()

# ── Day and hour bars ──────────────────────────────────────────────────────────
col_day, col_hour = st.columns(2)

with col_day:
    st.plotly_chart(day_of_week_bar(df), use_container_width=True)

with col_hour:
    st.plotly_chart(hour_of_day_bar(df), use_container_width=True)

st.divider()

# ── Posting frequency vs interactions ─────────────────────────────────────────
st.subheader("Posting Frequency vs Interactions")
monthly = monthly_totals(df)

if not monthly.empty and len(monthly) > 1:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=monthly["month"],
            y=monthly["post_count"],
            name="Posts per Month",
            marker_color="rgba(0,242,234,0.4)",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["month"],
            y=monthly["total_interactions"],
            name="Total Interactions",
            line_color="#00f2ea",
            mode="lines+markers",
        ),
        secondary_y=True,
    )
    fig.update_layout(
        title="Post Frequency vs Total Interactions by Month",
        hovermode="x unified",
    )
    fig.update_yaxes(title_text="Posts", secondary_y=False)
    fig.update_yaxes(title_text="Total Interactions", secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        "Check whether months where you posted more also got more total interactions — "
        "or whether quality beats quantity."
    )
else:
    st.info("Need at least 2 months of data to show frequency trends.")
