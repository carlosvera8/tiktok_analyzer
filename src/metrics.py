"""
metrics.py — Aggregate metric helpers used across multiple pages.
All functions accept DataFrames from session_state and return summary DataFrames or scalars.
"""

from collections import Counter

import pandas as pd
import numpy as np


DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

CAPTION_STOPWORDS = {
    "the", "a", "an", "is", "in", "it", "of", "to", "and", "or", "for",
    "with", "this", "that", "your", "you", "i", "me", "my", "we", "be",
    "are", "was", "were", "has", "have", "had", "do", "does", "did",
    "will", "would", "can", "could", "should", "just", "so", "but",
    "not", "im", "its", "at", "on", "by", "up", "if", "no", "out",
    "when", "who", "how", "what", "why", "which", "where", "about",
    "ever", "never", "always", "vs", "from", "into", "n/a", "na",
    "get", "got", "one", "two", "more", "most", "still", "its",
}


def top_posts(df: pd.DataFrame, n: int = 10, by: str = "total_interactions") -> pd.DataFrame:
    """Return top-n posts sorted by the given column, descending."""
    sort_col = by if by in df.columns else "total_interactions"
    return df.nlargest(n, sort_col).reset_index(drop=True)


def bottom_posts(df: pd.DataFrame, n: int = 10, by: str = "total_interactions") -> pd.DataFrame:
    """Return bottom-n posts sorted by the given column, ascending."""
    sort_col = by if by in df.columns else "total_interactions"
    valid = df[df["total_interactions"] > 0]
    return valid.nsmallest(n, sort_col).reset_index(drop=True)


def hashtag_performance(hashtags_df: pd.DataFrame, min_uses: int = 2) -> pd.DataFrame:
    """Summarize performance per hashtag, sorted by avg total interactions."""
    if hashtags_df.empty:
        return pd.DataFrame()

    agg = (
        hashtags_df.groupby("hashtag")
        .agg(
            uses=("post_id", "count"),
            avg_total_interactions=("total_interactions", "mean"),
            avg_likes=("likes", "mean"),
        )
        .round(2)
        .reset_index()
    )
    agg = agg[agg["uses"] >= min_uses]
    return agg.sort_values("avg_total_interactions", ascending=False)


def audio_performance(df: pd.DataFrame, min_uses: int = 2) -> pd.DataFrame:
    """
    Group posts by sound and compute average likes, saves, and total interactions.
    'N/A' sounds are labelled 'Original Audio'.
    Returns rows with at least min_uses posts, sorted by avg_total_interactions desc.
    """
    if "sound" not in df.columns:
        return pd.DataFrame()

    tmp = df.copy()
    tmp["sound_clean"] = tmp["sound"].str.strip().replace({"N/A": "Original Audio", "": "Original Audio"})

    agg = (
        tmp.groupby("sound_clean")
        .agg(
            uses=("post_id", "count"),
            avg_likes=("likes", "mean"),
            avg_saves=("saves", "mean"),
            avg_total_interactions=("total_interactions", "mean"),
        )
        .round(2)
        .reset_index()
        .rename(columns={"sound_clean": "sound"})
    )
    agg = agg[agg["uses"] >= min_uses]
    return agg.sort_values("avg_total_interactions", ascending=False)


def caption_ngrams(df: pd.DataFrame, n: int = 20, ngram: int = 1, subset: str = "all") -> list[tuple[str, int]]:
    """
    Extract top n-grams from captions.
    subset: 'all' | 'top_half' | 'bottom_half' (splits on total_interactions median)
    Returns list of (phrase, count) sorted by count desc.
    """
    if subset == "top_half":
        median = df["total_interactions"].median()
        text_df = df[df["total_interactions"] >= median]
    elif subset == "bottom_half":
        median = df["total_interactions"].median()
        text_df = df[df["total_interactions"] < median]
    else:
        text_df = df

    tokens_per_caption = []
    for caption in text_df["caption"].dropna():
        words = [
            w.strip("?!.,:#").lower()
            for w in str(caption).split()
            if not w.startswith("#")
        ]
        words = [w for w in words if w and w not in CAPTION_STOPWORDS and len(w) > 2]
        tokens_per_caption.append(words)

    if ngram == 1:
        all_tokens = [w for words in tokens_per_caption for w in words]
        return Counter(all_tokens).most_common(n)
    else:
        bigrams = []
        for words in tokens_per_caption:
            for i in range(len(words) - 1):
                bigrams.append(f"{words[i]} {words[i+1]}")
        return Counter(bigrams).most_common(n)


def posting_heatmap_data(df: pd.DataFrame) -> pd.DataFrame:
    """Build a pivot table: day_of_week × hour → avg total_interactions."""
    valid = df[df["hour"].notna() & df["day_of_week"].notna()].copy()
    if valid.empty:
        return pd.DataFrame()

    pivot = (
        valid.groupby(["day_of_week", "hour"])["total_interactions"]
        .mean()
        .round(2)
        .reset_index()
        .pivot(index="day_of_week", columns="hour", values="total_interactions")
    )
    day_index = [d for d in DAY_ORDER if d in pivot.index]
    return pivot.reindex(day_index)


def best_posting_windows(df: pd.DataFrame, top_n: int = 3) -> list[dict]:
    """Return top_n day+hour combinations by average total_interactions."""
    valid = df[df["hour"].notna() & df["day_of_week"].notna()].copy()
    if valid.empty:
        return []

    grouped = (
        valid.groupby(["day_of_week", "hour"])["total_interactions"]
        .mean()
        .round(2)
        .reset_index()
        .rename(columns={"total_interactions": "avg_value"})
        .sort_values("avg_value", ascending=False)
        .head(top_n)
    )

    results = []
    for _, row in grouped.iterrows():
        hour = int(row["hour"])
        am_pm = "AM" if hour < 12 else "PM"
        display_hour = hour % 12 or 12
        results.append({
            "day": row["day_of_week"],
            "hour_display": f"{display_hour}:00 {am_pm}",
            "avg_interactions": row["avg_value"],
        })
    return results


def monthly_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Return total interactions, likes, saves, and post count per month."""
    if "month" not in df.columns:
        return pd.DataFrame()
    return (
        df.groupby("month")
        .agg(
            post_count=("post_id", "count"),
            total_interactions=("total_interactions", "sum"),
            total_likes=("likes", "sum"),
            total_saves=("saves", "sum"),
        )
        .round(2)
        .reset_index()
        .sort_values("month")
    )


def kpi_summary(df: pd.DataFrame) -> dict:
    """Return headline KPIs for the Overview page."""
    total_posts = len(df)
    total_likes = int(df["likes"].sum())
    total_saves = int(df["saves"].sum())
    total_interactions = int(df["total_interactions"].sum())
    avg_save_rate = df["save_rate"].mean() if "save_rate" in df.columns else None

    top_save_idx = df["saves"].idxmax() if df["saves"].max() > 0 else None
    top_save_caption = df.loc[top_save_idx, "caption"][:60] if top_save_idx is not None else "N/A"

    top_like_idx = df["likes"].idxmax() if df["likes"].max() > 0 else None
    top_like_caption = df.loc[top_like_idx, "caption"][:60] if top_like_idx is not None else "N/A"

    # Top sound (most used, excluding original)
    top_sound = "N/A"
    if "sound" in df.columns:
        sounds = df["sound"].replace({"N/A": None, "": None}).dropna()
        if not sounds.empty:
            top_sound = Counter(sounds).most_common(1)[0][0]
            if len(top_sound) > 40:
                top_sound = top_sound[:40] + "…"

    # Most used hashtag
    most_used_hashtag = "none found"
    all_tags = []
    for raw in df["hashtags"].dropna():
        all_tags.extend([t for t in str(raw).split() if t.startswith("#")])
    if all_tags:
        most_used_hashtag = Counter(all_tags).most_common(1)[0][0]

    return {
        "total_posts": total_posts,
        "total_likes": total_likes,
        "total_saves": total_saves,
        "total_interactions": total_interactions,
        "avg_save_rate": round(avg_save_rate, 2) if avg_save_rate is not None and pd.notna(avg_save_rate) else None,
        "top_save_caption": top_save_caption,
        "top_like_caption": top_like_caption,
        "most_used_hashtag": most_used_hashtag,
        "top_sound": top_sound,
    }
