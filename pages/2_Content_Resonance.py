"""
2_Content_Resonance.py — Likes vs saves analysis, save rate, top/bottom post breakdown.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from src.metrics import top_posts, bottom_posts, hashtag_performance
from src.charts import (
    likes_vs_saves_scatter,
    save_rate_histogram,
    top_posts_bar,
    hashtag_performance_bar,
)

st.set_page_config(page_title="Content Resonance", page_icon="🎯", layout="wide")

if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df
hashtags_df = st.session_state.get("hashtags_df", pd.DataFrame())

st.title("Content Resonance")
st.markdown(
    "Understand how your content performs through **likes** and **saves** — "
    "likes signal immediate enjoyment, saves signal lasting value."
)

# ── Likes vs saves scatter ─────────────────────────────────────────────────────
st.subheader("Likes vs Saves: What Kind of Content Are You Making?")
st.caption(
    "Posts **above the dashed line** have more saves than likes — your audience finds them "
    "reference-worthy. Posts **below** are liked in the moment but not kept. "
    "Hover any point to see the caption."
)
st.plotly_chart(likes_vs_saves_scatter(df), use_container_width=True)

# Quick insight
keeper_count = (df["saves"] > df["likes"]).sum()
if keeper_count > 0:
    pct = round(keeper_count / len(df) * 100, 1)
    st.info(
        f"**{keeper_count} posts ({pct}%)** were saved more than liked — "
        "these are your highest-value pieces of content."
    )

st.divider()

# ── Top/Bottom posts ───────────────────────────────────────────────────────────
st.subheader("Top & Bottom Posts")
sort_options = {"Total Interactions": "total_interactions", "Likes": "likes", "Saves": "saves", "Save Rate": "save_rate"}
sort_label = st.selectbox("Rank by", list(sort_options.keys()), index=0)
sort_by = sort_options[sort_label]
n = st.slider("Posts to show", 5, 20, 10)

col_top, col_bot = st.columns(2)
with col_top:
    top_df = top_posts(df, n=n, by=sort_by)
    st.plotly_chart(top_posts_bar(top_df, n=n, by=sort_by, ascending=False), use_container_width=True)

with col_bot:
    bot_df = bottom_posts(df, n=n, by=sort_by)
    if not bot_df.empty:
        st.plotly_chart(top_posts_bar(bot_df, n=n, by=sort_by, ascending=True), use_container_width=True)
    else:
        st.info("Not enough data for bottom posts chart.")

st.divider()

# ── Save rate distribution ─────────────────────────────────────────────────────
st.subheader("Save Rate Distribution")
st.caption(
    "Save rate = saves / (likes + 1). A high save rate means viewers find the content "
    "useful enough to return to, not just scroll past."
)
col_hist, col_table = st.columns([3, 2])

with col_hist:
    st.plotly_chart(save_rate_histogram(df), use_container_width=True)

with col_table:
    sr_stats = df["save_rate"].describe().round(2)
    st.markdown("**Save Rate Stats**")
    st.dataframe(
        sr_stats.rename({
            "count": "Posts", "mean": "Avg %", "std": "Std Dev",
            "min": "Min %", "25%": "25th pct", "50%": "Median %",
            "75%": "75th pct", "max": "Max %"
        }).to_frame("Value"),
        use_container_width=True,
    )

st.divider()

# ── Full post table ────────────────────────────────────────────────────────────
st.subheader("All Posts")
display_cols = [c for c in ["post_id", "post_date", "caption", "likes", "saves", "save_rate", "total_interactions"] if c in df.columns]
sorted_df = df[display_cols].sort_values(sort_by, ascending=False, na_position="last")

st.dataframe(
    sorted_df,
    use_container_width=True,
    column_config={
        "post_date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        "caption": st.column_config.TextColumn("Caption", width="large"),
        "likes": st.column_config.NumberColumn("Likes", format="%d"),
        "saves": st.column_config.NumberColumn("Saves", format="%d"),
        "save_rate": st.column_config.NumberColumn("Save Rate %", format="%.1f%%"),
        "total_interactions": st.column_config.NumberColumn("Total", format="%d"),
    },
    hide_index=True,
)

st.divider()

# ── Hashtag performance ────────────────────────────────────────────────────────
st.subheader("Hashtag Performance")
st.caption("Hashtags sorted by average total interactions (likes + saves).")

if not hashtags_df.empty:
    hashtag_agg = hashtag_performance(hashtags_df, min_uses=1)
    if not hashtag_agg.empty:
        st.plotly_chart(hashtag_performance_bar(hashtag_agg), use_container_width=True)
        with st.expander("Hashtag data table"):
            st.dataframe(hashtag_agg, use_container_width=True, hide_index=True)
    else:
        st.info("No hashtags found with enough usage.")
else:
    st.info("No hashtag data available.")
