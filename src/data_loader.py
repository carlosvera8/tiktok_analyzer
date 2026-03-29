"""
data_loader.py — CSV ingestion, validation, and engagement metric computation.
All pages read from DataFrames produced here; only app.py calls these functions.
"""

import pandas as pd
import numpy as np
from typing import Optional


REQUIRED_POST_COLS = {
    "post_id", "post_date", "caption", "likes",
    "comments_count", "shares", "saves",
}

REQUIRED_COMMENT_COLS = {"post_id", "comment_text"}


def validate_posts_csv(df: pd.DataFrame) -> list[str]:
    """Return a list of error messages; empty list means valid."""
    errors = []
    missing = REQUIRED_POST_COLS - set(df.columns)
    if missing:
        errors.append(f"Missing required columns: {', '.join(sorted(missing))}")
    return errors


def validate_comments_csv(df: pd.DataFrame) -> list[str]:
    errors = []
    missing = REQUIRED_COMMENT_COLS - set(df.columns)
    if missing:
        errors.append(f"Missing required columns: {', '.join(sorted(missing))}")
    return errors


def _coerce_posts(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Numeric columns — coerce bad values to 0
    for col in ["likes", "comments_count", "shares", "saves", "views"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
        else:
            df[col] = 0

    # Date/time
    df["post_date"] = pd.to_datetime(df["post_date"], errors="coerce")

    if "post_time" in df.columns:
        df["post_time"] = df["post_time"].astype(str).str.strip()
    else:
        df["post_time"] = "12:00"

    # Parse hour and day of week from date + time
    df["post_datetime"] = pd.to_datetime(
        df["post_date"].dt.strftime("%Y-%m-%d") + " " + df["post_time"],
        errors="coerce",
    )
    df["hour"] = df["post_datetime"].dt.hour.fillna(12).astype(int)
    df["day_of_week"] = df["post_datetime"].dt.day_name().fillna("Unknown")
    df["month"] = df["post_datetime"].dt.to_period("M").astype(str)

    # String columns
    for col in ["caption", "hashtags", "ocr_text", "category"]:
        if col in df.columns:
            df[col] = df[col].fillna("").astype(str)
        else:
            df[col] = ""

    df["post_id"] = df["post_id"].astype(str).str.strip()

    return df


def _coerce_comments(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["post_id"] = df["post_id"].astype(str).str.strip()
    df["comment_text"] = df["comment_text"].fillna("").astype(str)

    if "likes_on_comment" in df.columns:
        df["likes_on_comment"] = (
            pd.to_numeric(df["likes_on_comment"], errors="coerce").fillna(0).astype(int)
        )
    else:
        df["likes_on_comment"] = 0

    if "is_reply" in df.columns:
        df["is_reply"] = df["is_reply"].astype(str).str.upper().isin(["TRUE", "1", "YES"])
    else:
        df["is_reply"] = False

    if "comment_id" not in df.columns:
        df["comment_id"] = [f"C_{i:04d}" for i in range(len(df))]

    return df


def compute_engagement(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add engagement_rate and comment_quality_ratio columns.

    engagement_rate = (likes + comments + shares + saves) / views * 100
    Falls back to absolute total_interactions when views == 0.

    comment_quality_ratio = comments / (likes + 1) * 100
    """
    df = df.copy()
    df["total_interactions"] = df["likes"] + df["comments_count"] + df["shares"] + df["saves"]

    mask_has_views = df["views"] > 0
    df["engagement_rate"] = np.where(
        mask_has_views,
        (df["total_interactions"] / df["views"] * 100).round(2),
        np.nan,
    )
    df["comment_quality_ratio"] = (
        df["comments_count"] / (df["likes"] + 1) * 100
    ).round(2)

    return df


def parse_hashtags(df: pd.DataFrame) -> pd.DataFrame:
    """
    Explode the hashtags column into one-row-per-hashtag DataFrame.
    Returned df has columns: post_id, hashtag, engagement_rate, total_interactions.
    """
    records = []
    for _, row in df.iterrows():
        raw = str(row.get("hashtags", "")).strip()
        tags = [t.strip().lower() for t in raw.split() if t.startswith("#")]
        for tag in tags:
            records.append({
                "post_id": row["post_id"],
                "hashtag": tag,
                "engagement_rate": row.get("engagement_rate"),
                "total_interactions": row.get("total_interactions", 0),
                "likes": row.get("likes", 0),
                "comments_count": row.get("comments_count", 0),
            })
    if not records:
        return pd.DataFrame(columns=["post_id", "hashtag", "engagement_rate", "total_interactions"])
    return pd.DataFrame(records)


def load_posts(file_obj) -> tuple[pd.DataFrame, list[str]]:
    """
    Load posts from a CSV file-like object.
    Returns (df, errors). errors is empty on success.
    """
    try:
        df = pd.read_csv(file_obj)
    except Exception as e:
        return pd.DataFrame(), [f"Could not read file: {e}"]

    errors = validate_posts_csv(df)
    if errors:
        return df, errors

    df = _coerce_posts(df)
    df = compute_engagement(df)
    return df, []


def load_comments(file_obj) -> tuple[pd.DataFrame, list[str]]:
    """
    Load comments from a CSV file-like object.
    Returns (df, errors). errors is empty on success.
    """
    try:
        df = pd.read_csv(file_obj)
    except Exception as e:
        return pd.DataFrame(), [f"Could not read file: {e}"]

    errors = validate_comments_csv(df)
    if errors:
        return df, errors

    df = _coerce_comments(df)
    return df, []


def load_posts_json(file_obj) -> tuple[pd.DataFrame, list[str]]:
    """
    Load posts from a JSON file-like object.

    Accepted shapes:
      - Array at root:          [{...}, {...}]
      - Object with list value: {"posts": [...]} / {"videos": [...]} / {"data": [...]}

    Each record should contain the same fields as the posts CSV template.
    Required: post_id, post_date, caption, likes, comments_count, shares, saves.
    """
    import json

    try:
        raw = json.load(file_obj)
    except Exception as e:
        return pd.DataFrame(), [f"Could not parse JSON: {e}"]

    # Unwrap common envelope shapes
    if isinstance(raw, dict):
        for key in ("posts", "videos", "data", "items"):
            if key in raw and isinstance(raw[key], list):
                raw = raw[key]
                break
        else:
            # Single object — wrap in list
            raw = [raw] if raw else []

    if not isinstance(raw, list):
        return pd.DataFrame(), ["JSON must be an array of post objects or an object wrapping one."]

    if len(raw) == 0:
        return pd.DataFrame(), ["JSON file contains no records."]

    try:
        df = pd.json_normalize(raw)
    except Exception as e:
        return pd.DataFrame(), [f"Could not normalize JSON records: {e}"]

    errors = validate_posts_csv(df)
    if errors:
        return df, errors

    df = _coerce_posts(df)
    df = compute_engagement(df)
    return df, []


def load_comments_json(file_obj) -> tuple[pd.DataFrame, list[str]]:
    """
    Load comments from a JSON file-like object.

    Accepted shapes:
      - Array at root:           [{...}, {...}]
      - Object with list value:  {"comments": [...]} / {"data": [...]}

    Each record should contain post_id and comment_text at minimum.
    """
    import json

    try:
        raw = json.load(file_obj)
    except Exception as e:
        return pd.DataFrame(), [f"Could not parse JSON: {e}"]

    if isinstance(raw, dict):
        for key in ("comments", "data", "items"):
            if key in raw and isinstance(raw[key], list):
                raw = raw[key]
                break
        else:
            raw = [raw] if raw else []

    if not isinstance(raw, list):
        return pd.DataFrame(), ["JSON must be an array of comment objects or an object wrapping one."]

    if len(raw) == 0:
        return pd.DataFrame(), ["JSON file contains no records."]

    try:
        df = pd.json_normalize(raw)
    except Exception as e:
        return pd.DataFrame(), [f"Could not normalize JSON records: {e}"]

    errors = validate_comments_csv(df)
    if errors:
        return df, errors

    df = _coerce_comments(df)
    return df, []
