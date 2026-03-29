"""
2_Content_Performance.py — Per-post breakdown, hashtag analysis, word clouds.
"""

import streamlit as st
import pandas as pd

from src.metrics import top_posts, bottom_posts, hashtag_performance, engagement_by_category
from src.charts import top_posts_bar, hashtag_performance_bar

st.set_page_config(page_title="Content Performance", page_icon="🎯", layout="wide")

# ── Guard ──────────────────────────────────────────────────────────────────────
if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df
hashtags_df = st.session_state.get("hashtags_df", pd.DataFrame())

st.title("Content Performance")
st.markdown("Which posts are winning, which are losing, and why.")

# ── Sort control ───────────────────────────────────────────────────────────────
sort_options = {
    "Engagement Rate": "engagement_rate",
    "Total Interactions": "total_interactions",
    "Likes": "likes",
    "Comments": "comments_count",
    "Shares": "shares",
    "Saves": "saves",
}
sort_by_label = st.selectbox("Sort posts by", list(sort_options.keys()), index=0)
sort_by = sort_options[sort_by_label]

# ── Full post table ────────────────────────────────────────────────────────────
st.subheader("All Posts")

display_cols = [
    c for c in
    ["post_id", "post_date", "caption", "category", "likes", "comments_count",
     "shares", "saves", "views", "engagement_rate", "comment_quality_ratio", "total_interactions"]
    if c in df.columns
]

sorted_df = df[display_cols].sort_values(sort_by, ascending=False, na_position="last")

st.dataframe(
    sorted_df,
    use_container_width=True,
    column_config={
        "post_date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        "caption": st.column_config.TextColumn("Caption", width="large"),
        "engagement_rate": st.column_config.NumberColumn("ER %", format="%.2f%%"),
        "comment_quality_ratio": st.column_config.NumberColumn("Comment Ratio %", format="%.2f%%"),
        "total_interactions": st.column_config.NumberColumn("Total", format="%d"),
        "likes": st.column_config.NumberColumn("Likes", format="%d"),
        "comments_count": st.column_config.NumberColumn("Comments", format="%d"),
        "shares": st.column_config.NumberColumn("Shares", format="%d"),
        "saves": st.column_config.NumberColumn("Saves", format="%d"),
        "views": st.column_config.NumberColumn("Views", format="%d"),
    },
    hide_index=True,
)

st.divider()

# ── Top + Bottom charts ────────────────────────────────────────────────────────
col_top, col_bot = st.columns(2)

with col_top:
    n = st.slider("Number of posts to show", 5, 20, 10, key="top_n")
    top_df = top_posts(df, n=n, by=sort_by)
    st.plotly_chart(top_posts_bar(top_df, n=n, ascending=False), use_container_width=True)

with col_bot:
    bot_df = bottom_posts(df, n=n, by=sort_by)
    if not bot_df.empty:
        st.plotly_chart(top_posts_bar(bot_df, n=n, ascending=True), use_container_width=True)
    else:
        st.info("Not enough data for bottom posts chart.")

st.divider()

# ── Hashtag performance ────────────────────────────────────────────────────────
st.subheader("Hashtag Performance")
st.caption(
    "Hashtags sorted by average engagement rate. "
    "'Uses' shows how many times each hashtag appeared."
)

if not hashtags_df.empty:
    hashtag_agg = hashtag_performance(hashtags_df, min_uses=1)
    if not hashtag_agg.empty:
        st.plotly_chart(hashtag_performance_bar(hashtag_agg), use_container_width=True)

        with st.expander("Hashtag data table"):
            st.dataframe(
                hashtag_agg,
                use_container_width=True,
                column_config={
                    "avg_engagement_rate": st.column_config.NumberColumn("Avg ER %", format="%.2f%%"),
                    "avg_total_interactions": st.column_config.NumberColumn("Avg Interactions", format="%.0f"),
                },
                hide_index=True,
            )
    else:
        st.info("No hashtag data found. Add a 'hashtags' column to your posts CSV.")
else:
    st.info("No hashtag data available.")

st.divider()

# ── Category breakdown ─────────────────────────────────────────────────────────
st.subheader("Performance by Category")

cat_df = engagement_by_category(df)
if not cat_df.empty:
    import plotly.express as px
    fig = px.bar(
        cat_df,
        x="avg_engagement_rate",
        y="category",
        orientation="h",
        text="post_count",
        labels={
            "avg_engagement_rate": "Avg Engagement Rate (%)",
            "category": "Category",
            "post_count": "Posts",
        },
        title="Avg Engagement Rate by Category",
        color="avg_engagement_rate",
        color_continuous_scale="Teal",
    )
    fig.update_traces(texttemplate="%{text} posts", textposition="outside")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info(
        "Add a 'category' column to your posts CSV to see performance by content category. "
        "Example values: Food, Culture, Travel, etc."
    )

# ── Word cloud ─────────────────────────────────────────────────────────────────
st.divider()
st.subheader("Caption Word Cloud")
st.caption("Most frequent words in captions of your top-performing posts.")

try:
    from wordcloud import WordCloud, STOPWORDS
    import matplotlib.pyplot as plt

    top_captions = top_posts(df, n=max(len(df) // 2, 5), by=sort_by)["caption"].str.cat(sep=" ")

    if top_captions.strip():
        stopwords = STOPWORDS | {
            "the", "a", "an", "is", "in", "it", "of", "to", "and", "or",
            "for", "with", "this", "that", "your", "you", "i", "me", "my",
            "we", "be", "are", "was", "were", "has", "have", "had", "do",
            "does", "did", "will", "would", "can", "could", "should",
        }
        wc = WordCloud(
            width=900, height=400,
            background_color="black",
            colormap="cool",
            stopwords=stopwords,
            max_words=80,
        ).generate(top_captions)

        fig_wc, ax = plt.subplots(figsize=(10, 4))
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        st.pyplot(fig_wc)
    else:
        st.info("No caption text to generate word cloud.")
except ImportError:
    st.info("Install `wordcloud` and `matplotlib` to see caption word clouds.")
