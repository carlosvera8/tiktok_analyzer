"""
1_Overview.py — Account-level KPIs and engagement trends.
"""

import streamlit as st
from src.metrics import kpi_summary, monthly_totals
from src.charts import interactions_over_time, monthly_interactions_bar, likes_vs_saves_pie

st.set_page_config(page_title="Overview", page_icon="📈", layout="wide")

if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df

st.title("Overview")
st.markdown("Your account's headline numbers at a glance.")

# ── KPI Cards ──────────────────────────────────────────────────────────────────
kpis = kpi_summary(df)

col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.metric("Total Posts", kpis["total_posts"])
with col2:
    st.metric("Total Likes", f"{kpis['total_likes']:,}")
with col3:
    st.metric("Total Saves", f"{kpis['total_saves']:,}")
with col4:
    avg_sr = kpis["avg_save_rate"]
    st.metric(
        "Avg Save Rate",
        f"{avg_sr:.1f}%" if avg_sr is not None else "N/A",
        help="saves / (likes + 1) × 100 — how often viewers save vs just like",
    )
with col5:
    st.metric("Most Used Hashtag", kpis["most_used_hashtag"])

st.divider()

# ── Interactions over time ─────────────────────────────────────────────────────
st.plotly_chart(interactions_over_time(df), use_container_width=True)
st.caption(
    "Each point is a post. Spikes show which topics resonated most at that time. "
    "Hover to see the caption."
)

st.divider()

# ── Monthly bar + likes vs saves breakdown ─────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.plotly_chart(monthly_interactions_bar(df), use_container_width=True)

with col_right:
    st.plotly_chart(likes_vs_saves_pie(df), use_container_width=True)
    total = kpis["total_likes"] + kpis["total_saves"]
    if total > 0:
        save_pct = round(kpis["total_saves"] / total * 100, 1)
        if save_pct > 30:
            st.caption(
                f"{save_pct}% of interactions are saves — your content has strong reference value. "
                "People are bookmarking posts to come back to."
            )
        else:
            st.caption(
                f"{save_pct}% of interactions are saves. Likes dominate — your content is entertaining "
                "in the moment. Increasing saves means producing more reference-worthy content."
            )

st.divider()

# ── Top posts summary ──────────────────────────────────────────────────────────
col_like, col_save = st.columns(2)

with col_like:
    st.subheader("Most Liked Post")
    st.markdown(f"> {kpis['top_like_caption']}…")

with col_save:
    st.subheader("Most Saved Post")
    st.markdown(f"> {kpis['top_save_caption']}…")
    st.caption("Saves signal content your audience finds valuable enough to return to.")
