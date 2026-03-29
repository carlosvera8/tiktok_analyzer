"""
3_Audience_Insights.py — Comment sentiment, audience questions, and recurring themes.
"""

import streamlit as st
import pandas as pd

from src.sentiment import tag_sentiment, sentiment_summary, top_phrases
from src.charts import (
    sentiment_pie,
    sentiment_over_time,
    question_words_bar,
    comment_length_histogram,
    top_commented_posts_bar,
)

st.set_page_config(page_title="Audience Insights", page_icon="👥", layout="wide")

# ── Guard ──────────────────────────────────────────────────────────────────────
if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df

if st.session_state.get("comments_df") is None:
    st.warning(
        "This page requires comment data. "
        "Upload a comments CSV on the Home page to unlock audience insights."
    )
    st.info(
        "Your comments CSV should have columns: post_id, comment_text. "
        "Download the template from the Home page."
    )
    st.stop()

# ── Tag sentiment (cached in session state) ────────────────────────────────────
if "comments_df_tagged" not in st.session_state:
    with st.spinner("Analyzing comment sentiment..."):
        st.session_state.comments_df_tagged = tag_sentiment(st.session_state.comments_df)

comments_df = st.session_state.comments_df_tagged

# Filter out replies by default
include_replies = st.sidebar.checkbox("Include reply comments", value=False)
if not include_replies and "is_reply" in comments_df.columns:
    comments_df = comments_df[~comments_df["is_reply"]]

st.title("Audience Insights")
st.markdown(
    f"Analyzing **{len(comments_df):,} comments** across {comments_df['post_id'].nunique()} posts."
)

# ── Sentiment summary cards ────────────────────────────────────────────────────
summary = sentiment_summary(comments_df)

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Comments", f"{len(comments_df):,}")
with col2:
    st.metric("Positive", f"{summary.get('positive', 0):.1f}%")
with col3:
    st.metric("Neutral", f"{summary.get('neutral', 0):.1f}%")
with col4:
    st.metric("Negative", f"{summary.get('negative', 0):.1f}%")

st.divider()

# ── Sentiment charts ───────────────────────────────────────────────────────────
col_pie, col_timeline = st.columns(2)

with col_pie:
    st.plotly_chart(sentiment_pie(comments_df), use_container_width=True)
    st.caption(
        "A high % of neutral comments is normal for opinion-based posts. "
        "Negative comments often signal strong engagement — people care enough to push back."
    )

with col_timeline:
    st.plotly_chart(sentiment_over_time(df, comments_df), use_container_width=True)
    st.caption("Track whether your audience sentiment shifts as your content evolves.")

st.divider()

# ── What questions does your audience ask? ────────────────────────────────────
st.subheader("What Questions Is Your Audience Asking?")
st.caption(
    "Comments that start with a question word reveal what your audience is curious about. "
    "These are direct content ideas."
)

st.plotly_chart(question_words_bar(comments_df), use_container_width=True)

# Show actual question comments
with st.expander("See actual question comments"):
    question_words = {"what", "how", "why", "where", "who", "which", "when", "is", "are", "do", "does", "can"}
    q_comments = comments_df[
        comments_df["comment_text"].str.strip().str.lower().str.split().str[0].isin(question_words)
    ].sort_values("likes_on_comment", ascending=False)

    if not q_comments.empty:
        display = q_comments[["post_id", "comment_text", "likes_on_comment"]].head(30)
        st.dataframe(display, use_container_width=True, hide_index=True)
    else:
        st.info("No question-starting comments found.")

st.divider()

# ── Recurring themes (bigrams) ─────────────────────────────────────────────────
st.subheader("Recurring Phrases in Comments")

col_bi, col_uni = st.columns(2)

with col_bi:
    bigrams = top_phrases(comments_df, n=15, ngram=2)
    if bigrams:
        phrases, counts = zip(*bigrams)
        import plotly.express as px
        fig = px.bar(
            x=list(counts), y=list(phrases), orientation="h",
            labels={"x": "Occurrences", "y": "Phrase"},
            title="Top Bigrams (2-word phrases)",
            color_discrete_sequence=["#00f2ea"],
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

with col_uni:
    unigrams = top_phrases(comments_df, n=15, ngram=1)
    if unigrams:
        words, counts = zip(*unigrams)
        fig = px.bar(
            x=list(counts), y=list(words), orientation="h",
            labels={"x": "Occurrences", "y": "Word"},
            title="Top Single Words",
            color_discrete_sequence=["#ff0050"],
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── Comment length distribution ────────────────────────────────────────────────
col_len, col_top = st.columns(2)

with col_len:
    st.plotly_chart(comment_length_histogram(comments_df), use_container_width=True)
    avg_len = int(comments_df["comment_text"].str.len().mean())
    st.caption(
        f"Average comment length: {avg_len} characters. "
        "Longer comments indicate deeper audience engagement with your content."
    )

with col_top:
    if len(df) >= 3:
        st.plotly_chart(top_commented_posts_bar(df, comments_df, n=min(8, len(df))), use_container_width=True)
    else:
        st.info("Need at least 3 posts to show the most-commented breakdown.")

st.divider()

# ── Word cloud from comments ───────────────────────────────────────────────────
st.subheader("Comment Word Cloud")
st.caption("What words your audience uses most — reflecting their mindset when engaging with your content.")

try:
    from wordcloud import WordCloud, STOPWORDS
    import matplotlib.pyplot as plt

    all_text = " ".join(comments_df["comment_text"].dropna())
    if all_text.strip():
        stopwords = STOPWORDS | {
            "the", "a", "an", "is", "in", "it", "of", "to", "and", "or",
            "for", "with", "this", "that", "you", "your", "i", "me", "my",
            "we", "be", "are", "was", "were", "has", "have", "had", "do",
            "does", "did", "will", "would", "can", "could", "should",
            "just", "so", "but", "not", "im", "its",
        }
        wc = WordCloud(
            width=900, height=350,
            background_color="black",
            colormap="RdYlGn",
            stopwords=stopwords,
            max_words=100,
        ).generate(all_text)

        fig_wc, ax = plt.subplots(figsize=(10, 4))
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        st.pyplot(fig_wc)
    else:
        st.info("No comment text to generate word cloud.")
except ImportError:
    st.info("Install `wordcloud` and `matplotlib` to see the comment word cloud.")
