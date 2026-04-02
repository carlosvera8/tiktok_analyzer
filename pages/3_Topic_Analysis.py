"""
3_Topic_Analysis.py — Caption word patterns, question vs statement framing, topic clusters.
"""

import streamlit as st
import pandas as pd

from src.metrics import caption_ngrams, top_posts
from src.charts import ngrams_bar, caption_length_scatter

st.set_page_config(page_title="Topic Analysis", page_icon="💬", layout="wide")

if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df

st.title("Topic Analysis")
st.markdown(
    "Discover which topics, words, and caption formats drive the most saves and likes "
    "— built entirely from your caption text."
)

# ── Question vs statement ──────────────────────────────────────────────────────
st.subheader("Question Posts vs Statement Posts")

df_analysis = df.copy()
df_analysis["is_question"] = df_analysis["caption"].str.contains(r"\?", na=False)

q_df = df_analysis[df_analysis["is_question"]]
s_df = df_analysis[~df_analysis["is_question"]]

q_avg = q_df["total_interactions"].mean() if not q_df.empty else 0
s_avg = s_df["total_interactions"].mean() if not s_df.empty else 0
q_save_avg = q_df["save_rate"].mean() if not q_df.empty else 0
s_save_avg = s_df["save_rate"].mean() if not s_df.empty else 0

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Question Posts", len(q_df), help="Captions containing '?'")
with col2:
    st.metric("Statement Posts", len(s_df), help="Captions without '?'")
with col3:
    delta = round(q_avg - s_avg, 1)
    st.metric(
        "Avg Interactions — Questions",
        f"{q_avg:.1f}",
        delta=f"{delta:+.1f} vs statements",
        delta_color="normal",
    )
with col4:
    delta_sr = round(q_save_avg - s_save_avg, 1)
    st.metric(
        "Avg Save Rate — Questions",
        f"{q_save_avg:.1f}%",
        delta=f"{delta_sr:+.1f}% vs statements",
        delta_color="normal",
    )

if not q_df.empty and not s_df.empty:
    if q_avg > s_avg:
        st.success(
            f"Questions outperform statements by **{abs(delta):.1f} interactions** on average. "
            "Keep leading with questions."
        )
    else:
        st.info(
            f"Statements are slightly outperforming questions by **{abs(delta):.1f} interactions** on average. "
            "Consider testing bolder declarative statements."
        )

st.divider()

# ── Top words: high-save vs low-save posts ─────────────────────────────────────
st.subheader("Words in High-Save vs Low-Save Posts")
st.caption(
    "Comparing the most frequent words in posts above the median save count "
    "vs those at or below. Words that appear in high-save posts reveal what topics "
    "your audience finds reference-worthy."
)

col_hi, col_lo = st.columns(2)

with col_hi:
    top_words_hi = caption_ngrams(df, n=15, ngram=1, subset="top_half")
    st.plotly_chart(
        ngrams_bar(top_words_hi, title="Top Words — High-Save Posts", color="#00f2ea"),
        use_container_width=True,
    )

with col_lo:
    top_words_lo = caption_ngrams(df, n=15, ngram=1, subset="bottom_half")
    st.plotly_chart(
        ngrams_bar(top_words_lo, title="Top Words — Low-Save Posts", color="#ff0050"),
        use_container_width=True,
    )

st.divider()

# ── Bigrams ────────────────────────────────────────────────────────────────────
st.subheader("Most Common 2-Word Phrases")
st.caption("Frequent bigrams reveal the recurring frames and topics across your posts.")

col_bi_hi, col_bi_lo = st.columns(2)

with col_bi_hi:
    bigrams_hi = caption_ngrams(df, n=12, ngram=2, subset="top_half")
    st.plotly_chart(
        ngrams_bar(bigrams_hi, title="Bigrams — High-Save Posts", color="#00f2ea"),
        use_container_width=True,
    )

with col_bi_lo:
    bigrams_lo = caption_ngrams(df, n=12, ngram=2, subset="bottom_half")
    st.plotly_chart(
        ngrams_bar(bigrams_lo, title="Bigrams — Low-Save Posts", color="#ff0050"),
        use_container_width=True,
    )

st.divider()

# ── Caption length vs performance ──────────────────────────────────────────────
st.subheader("Caption Length vs Interactions")
st.caption("Does length matter? Hover any point to see the caption.")
st.plotly_chart(caption_length_scatter(df), use_container_width=True)

# Show correlation
corr = df.copy()
corr["caption_length"] = corr["caption"].str.len()
r = corr["caption_length"].corr(corr["total_interactions"])
if abs(r) > 0.2:
    direction = "positively" if r > 0 else "negatively"
    st.caption(f"Caption length is {direction} correlated with interactions (r = {r:.2f}).")
else:
    st.caption(f"Caption length has little correlation with interactions (r = {r:.2f}).")

st.divider()

# ── Word cloud ─────────────────────────────────────────────────────────────────
st.subheader("Caption Word Cloud")
st.caption("Most frequent words across all captions. Size = frequency.")

try:
    from wordcloud import WordCloud, STOPWORDS
    import matplotlib.pyplot as plt
    from src.metrics import CAPTION_STOPWORDS

    all_text = " ".join(df["caption"].dropna())
    stopwords = STOPWORDS | CAPTION_STOPWORDS

    if all_text.strip():
        wc = WordCloud(
            width=1000, height=400,
            background_color="black",
            colormap="cool",
            stopwords=stopwords,
            max_words=100,
        ).generate(all_text)

        fig_wc, ax = plt.subplots(figsize=(12, 4))
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        st.pyplot(fig_wc)
except ImportError:
    st.info("Install `wordcloud` and `matplotlib` to see the word cloud.")

st.divider()

# ── Top posts table ────────────────────────────────────────────────────────────
st.subheader("Your Top 20 Posts by Saves")
top20 = top_posts(df, n=20, by="saves")
display_cols = [c for c in ["post_date", "caption", "likes", "saves", "save_rate", "total_interactions"] if c in top20.columns]
st.dataframe(
    top20[display_cols],
    use_container_width=True,
    column_config={
        "post_date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        "caption": st.column_config.TextColumn("Caption", width="large"),
        "saves": st.column_config.NumberColumn("Saves", format="%d"),
        "likes": st.column_config.NumberColumn("Likes", format="%d"),
        "save_rate": st.column_config.NumberColumn("Save Rate %", format="%.1f%%"),
        "total_interactions": st.column_config.NumberColumn("Total", format="%d"),
    },
    hide_index=True,
)
