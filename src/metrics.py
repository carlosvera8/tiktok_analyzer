"""
metrics.py — Aggregate metric helpers used across multiple pages.
All functions accept DataFrames from session_state and return summary DataFrames or scalars.
"""

import pandas as pd
import numpy as np


DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def top_posts(df: pd.DataFrame, n: int = 10, by: str = "engagement_rate") -> pd.DataFrame:
    """Return top-n posts sorted by the given column, descending."""
    sort_col = by if by in df.columns else "total_interactions"
    return df.nlargest(n, sort_col).reset_index(drop=True)


def bottom_posts(df: pd.DataFrame, n: int = 10, by: str = "engagement_rate") -> pd.DataFrame:
    """Return bottom-n posts sorted by the given column, ascending."""
    sort_col = by if by in df.columns else "total_interactions"
    # Only consider rows with enough interactions to be meaningful
    valid = df[df["total_interactions"] > 0]
    return valid.nsmallest(n, sort_col).reset_index(drop=True)


def engagement_by_category(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate average engagement metrics per category.
    Returns a DataFrame sorted by avg engagement_rate descending.
    """
    if "category" not in df.columns or df["category"].str.strip().eq("").all():
        return pd.DataFrame()

    cat_df = df[df["category"].str.strip() != ""].copy()
    agg = (
        cat_df.groupby("category")
        .agg(
            post_count=("post_id", "count"),
            avg_likes=("likes", "mean"),
            avg_comments=("comments_count", "mean"),
            avg_shares=("shares", "mean"),
            avg_saves=("saves", "mean"),
            avg_engagement_rate=("engagement_rate", "mean"),
            avg_total_interactions=("total_interactions", "mean"),
        )
        .round(1)
        .reset_index()
    )
    return agg.sort_values("avg_engagement_rate", ascending=False, na_position="last")


def hashtag_performance(hashtags_df: pd.DataFrame, min_uses: int = 2) -> pd.DataFrame:
    """
    Summarize performance per hashtag.
    Filters to hashtags used at least min_uses times for statistical relevance.
    """
    if hashtags_df.empty:
        return pd.DataFrame()

    agg = (
        hashtags_df.groupby("hashtag")
        .agg(
            uses=("post_id", "count"),
            avg_engagement_rate=("engagement_rate", "mean"),
            avg_total_interactions=("total_interactions", "mean"),
            avg_likes=("likes", "mean"),
            avg_comments=("comments_count", "mean"),
        )
        .round(2)
        .reset_index()
    )
    agg = agg[agg["uses"] >= min_uses]
    return agg.sort_values("avg_engagement_rate", ascending=False, na_position="last")


def posting_heatmap_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build a pivot table: day_of_week × hour → avg engagement_rate (or total_interactions).
    Suitable for a Plotly heatmap.
    """
    valid = df[df["hour"].notna() & df["day_of_week"].notna()].copy()
    if valid.empty:
        return pd.DataFrame()

    metric = "engagement_rate" if valid["engagement_rate"].notna().any() else "total_interactions"
    pivot = (
        valid.groupby(["day_of_week", "hour"])[metric]
        .mean()
        .round(2)
        .reset_index()
        .pivot(index="day_of_week", columns="hour", values=metric)
    )
    # Reorder days
    day_index = [d for d in DAY_ORDER if d in pivot.index]
    pivot = pivot.reindex(day_index)
    return pivot


def best_posting_windows(df: pd.DataFrame, top_n: int = 3) -> list[dict]:
    """
    Return top_n day+hour combinations by average engagement.
    Each result is a dict with day, hour, avg_engagement.
    """
    valid = df[df["hour"].notna() & df["day_of_week"].notna()].copy()
    if valid.empty:
        return []

    metric = "engagement_rate" if valid["engagement_rate"].notna().any() else "total_interactions"
    grouped = (
        valid.groupby(["day_of_week", "hour"])[metric]
        .mean()
        .round(2)
        .reset_index()
        .rename(columns={metric: "avg_value"})
    )
    grouped = grouped.sort_values("avg_value", ascending=False).head(top_n)

    results = []
    for _, row in grouped.iterrows():
        hour = int(row["hour"])
        am_pm = "AM" if hour < 12 else "PM"
        display_hour = hour if hour <= 12 else hour - 12
        display_hour = 12 if display_hour == 0 else display_hour
        results.append({
            "day": row["day_of_week"],
            "hour_display": f"{display_hour}:00 {am_pm}",
            "avg_engagement": row["avg_value"],
        })
    return results


def monthly_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Return total interactions and post count per month."""
    if "month" not in df.columns:
        return pd.DataFrame()
    return (
        df.groupby("month")
        .agg(
            post_count=("post_id", "count"),
            total_interactions=("total_interactions", "sum"),
            avg_engagement_rate=("engagement_rate", "mean"),
        )
        .round(2)
        .reset_index()
        .sort_values("month")
    )


def kpi_summary(df: pd.DataFrame) -> dict:
    """Return a dict of headline KPIs for the Overview page."""
    total_posts = len(df)
    total_interactions = int(df["total_interactions"].sum())
    avg_er = df["engagement_rate"].mean()
    best_er = df["engagement_rate"].max()
    best_post_id = (
        df.loc[df["engagement_rate"].idxmax(), "post_id"]
        if df["engagement_rate"].notna().any()
        else "N/A"
    )
    most_liked = df.loc[df["likes"].idxmax(), "post_id"] if len(df) > 0 else "N/A"

    # Most used hashtag
    most_used_hashtag = "N/A"
    all_tags = []
    for raw in df["hashtags"].dropna():
        all_tags.extend([t for t in str(raw).split() if t.startswith("#")])
    if all_tags:
        from collections import Counter
        most_used_hashtag = Counter(all_tags).most_common(1)[0][0]

    return {
        "total_posts": total_posts,
        "total_interactions": total_interactions,
        "avg_engagement_rate": round(avg_er, 2) if pd.notna(avg_er) else None,
        "best_engagement_rate": round(best_er, 2) if pd.notna(best_er) else None,
        "best_post_id": best_post_id,
        "most_liked_post_id": most_liked,
        "most_used_hashtag": most_used_hashtag,
    }
