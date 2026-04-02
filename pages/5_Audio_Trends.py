"""
5_Audio_Trends.py — Sound performance analysis across posts.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from src.metrics import audio_performance
from src.charts import audio_performance_bar

st.set_page_config(page_title="Audio Trends", page_icon="🎵", layout="wide")

if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df

if "sound" not in df.columns or df["sound"].isna().all():
    st.warning("No sound data found in your export.")
    st.stop()

st.title("Audio Trends")
st.markdown("Which sounds are used on your most-saved and most-liked posts.")

# ── Clean up sound field ────────────────────────────────────────────────────────
df_audio = df.copy()
df_audio["sound_clean"] = df_audio["sound"].str.strip().replace({"N/A": "Original Audio", "": "Original Audio"})
df_audio["is_original"] = df_audio["sound_clean"] == "Original Audio"

# ── KPI cards ──────────────────────────────────────────────────────────────────
total_sounds = df_audio["sound_clean"].nunique()
original_count = df_audio["is_original"].sum()
original_pct = round(original_count / len(df_audio) * 100, 1)
licensed_count = (~df_audio["is_original"]).sum()

original_avg = df_audio[df_audio["is_original"]]["total_interactions"].mean()
licensed_avg = df_audio[~df_audio["is_original"]]["total_interactions"].mean()

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Unique Sounds Used", total_sounds)
with col2:
    st.metric("Original Audio Posts", f"{original_count} ({original_pct}%)")
with col3:
    st.metric("Licensed Audio Posts", licensed_count)
with col4:
    if original_avg > 0 and licensed_avg > 0:
        delta = round(original_avg - licensed_avg, 1)
        st.metric(
            "Orig. vs Licensed Avg",
            f"{original_avg:.1f} vs {licensed_avg:.1f}",
            delta=f"{delta:+.1f} for original",
            delta_color="normal",
            help="Avg total interactions: original audio vs licensed",
        )

if original_avg > 0 and licensed_avg > 0:
    if original_avg > licensed_avg:
        st.success(
            f"Posts with **original audio** average **{original_avg:.1f} interactions** "
            f"vs {licensed_avg:.1f} for licensed sounds. Your audience engages more when you use your own audio."
        )
    else:
        st.info(
            f"Posts with **licensed audio** average **{licensed_avg:.1f} interactions** "
            f"vs {original_avg:.1f} for original. Trending sounds may be giving you a reach boost."
        )

st.divider()

# ── Top sounds by avg interactions ────────────────────────────────────────────
st.subheader("Top Sounds by Avg Interactions")
st.caption("Only shows sounds used on 2+ posts for statistical reliability. Hover to see counts.")

audio_df = audio_performance(df, min_uses=2)
if not audio_df.empty:
    st.plotly_chart(audio_performance_bar(audio_df, n=15), use_container_width=True)
else:
    st.info("No sounds were used on 2 or more posts.")

st.divider()

# ── Sound frequency table ──────────────────────────────────────────────────────
st.subheader("All Sounds Used")

sound_counts = (
    df_audio.groupby("sound_clean")
    .agg(
        uses=("post_id", "count"),
        avg_likes=("likes", "mean"),
        avg_saves=("saves", "mean"),
        avg_total=("total_interactions", "mean"),
    )
    .round(1)
    .reset_index()
    .rename(columns={"sound_clean": "sound", "avg_total": "avg_interactions"})
    .sort_values("uses", ascending=False)
)

tab_freq, tab_perf = st.tabs(["By Usage Frequency", "By Avg Performance"])

with tab_freq:
    st.dataframe(
        sound_counts.sort_values("uses", ascending=False),
        use_container_width=True,
        column_config={
            "sound": st.column_config.TextColumn("Sound", width="large"),
            "uses": st.column_config.NumberColumn("Times Used", format="%d"),
            "avg_likes": st.column_config.NumberColumn("Avg Likes", format="%.1f"),
            "avg_saves": st.column_config.NumberColumn("Avg Saves", format="%.1f"),
            "avg_interactions": st.column_config.NumberColumn("Avg Total", format="%.1f"),
        },
        hide_index=True,
    )

with tab_perf:
    st.dataframe(
        sound_counts.sort_values("avg_interactions", ascending=False),
        use_container_width=True,
        column_config={
            "sound": st.column_config.TextColumn("Sound", width="large"),
            "uses": st.column_config.NumberColumn("Times Used", format="%d"),
            "avg_likes": st.column_config.NumberColumn("Avg Likes", format="%.1f"),
            "avg_saves": st.column_config.NumberColumn("Avg Saves", format="%.1f"),
            "avg_interactions": st.column_config.NumberColumn("Avg Total", format="%.1f"),
        },
        hide_index=True,
    )

st.divider()

# ── Sound usage over time ──────────────────────────────────────────────────────
st.subheader("Original vs Licensed Audio Over Time")
st.caption("Are you using more or less original audio over time?")

if "month" in df_audio.columns:
    monthly_audio = (
        df_audio.groupby(["month", "is_original"])
        .size()
        .reset_index(name="count")
    )
    monthly_audio["type"] = monthly_audio["is_original"].map({True: "Original Audio", False: "Licensed"})

    fig = px.bar(
        monthly_audio,
        x="month",
        y="count",
        color="type",
        barmode="stack",
        labels={"month": "Month", "count": "Posts", "type": "Audio Type"},
        title="Original vs Licensed Audio by Month",
        color_discrete_map={"Original Audio": "#00f2ea", "Licensed": "#ff0050"},
    )
    st.plotly_chart(fig, use_container_width=True)
