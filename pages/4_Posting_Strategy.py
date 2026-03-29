"""
4_Posting_Strategy.py — Day/time heatmap and optimal posting window analysis.
"""

import streamlit as st
import pandas as pd

from src.metrics import posting_heatmap_data, best_posting_windows, monthly_totals
from src.charts import posting_heatmap, day_of_week_bar, hour_of_day_bar

st.set_page_config(page_title="Posting Strategy", page_icon="🕐", layout="wide")

# ── Guard ──────────────────────────────────────────────────────────────────────
if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df

st.title("Posting Strategy")
st.markdown(
    "Find the days and times when your content performs best. "
    "The heatmap is your single most actionable chart."
)

# ── Check for time data ────────────────────────────────────────────────────────
has_time_data = (
    "hour" in df.columns
    and df["hour"].notna().any()
    and "day_of_week" in df.columns
    and df["day_of_week"].notna().any()
)

if not has_time_data:
    st.warning(
        "No posting time data found. Add a `post_time` column (HH:MM format) "
        "to your posts CSV to unlock timing analysis."
    )
    st.stop()

# ── Best posting windows summary ───────────────────────────────────────────────
windows = best_posting_windows(df, top_n=3)
if windows:
    st.subheader("Your Best Posting Windows")
    cols = st.columns(len(windows))
    for col, w in zip(cols, windows):
        metric_label = (
            f"{w['avg_engagement']:+.2f}% ER"
            if w["avg_engagement"] is not None and not pd.isna(w["avg_engagement"])
            else f"{w['avg_engagement']:.0f} interactions"
        )
        col.metric(
            f"{w['day']} at {w['hour_display']}",
            metric_label,
            help="Average engagement for posts made at this day/time",
        )
    st.caption(
        "These are computed from your actual post history. "
        "The more posts you have, the more reliable these windows are."
    )
    st.divider()

# ── Main heatmap ───────────────────────────────────────────────────────────────
st.subheader("Engagement Heatmap: Day × Hour")
pivot = posting_heatmap_data(df)
if not pivot.empty:
    st.plotly_chart(posting_heatmap(pivot), use_container_width=True)
    st.caption(
        "Darker = higher average engagement. Blank cells mean you haven't posted at that time yet."
    )
else:
    st.info("Not enough data to build the heatmap. Post more and check back.")

st.divider()

# ── Day of week + Hour of day bars ────────────────────────────────────────────
col_day, col_hour = st.columns(2)

with col_day:
    st.plotly_chart(day_of_week_bar(df), use_container_width=True)

with col_hour:
    st.plotly_chart(hour_of_day_bar(df), use_container_width=True)

st.divider()

# ── Posting frequency vs engagement ───────────────────────────────────────────
st.subheader("Post Frequency vs Engagement")
monthly = monthly_totals(df)
if not monthly.empty and len(monthly) > 1:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=monthly["month"], y=monthly["post_count"], name="Posts per Month", opacity=0.6),
        secondary_y=False,
    )
    if monthly["avg_engagement_rate"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=monthly["month"],
                y=monthly["avg_engagement_rate"],
                name="Avg Engagement Rate (%)",
                line_color="#00f2ea",
                mode="lines+markers",
            ),
            secondary_y=True,
        )
    fig.update_layout(
        title="Post Frequency vs Avg Engagement Rate",
        hovermode="x unified",
    )
    fig.update_yaxes(title_text="Posts", secondary_y=False)
    fig.update_yaxes(title_text="Avg ER (%)", secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        "Check whether months where you posted more had better or worse engagement. "
        "Quality often beats quantity."
    )
else:
    st.info("Need at least 2 months of data to show frequency trends.")
