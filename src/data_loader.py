"""
data_loader.py — Data ingestion, validation, and engagement metric computation.
Primary source: TikTok official data export (user_data_tiktok.json).
Fallback: CSV (used only for sample data).
All pages read from DataFrames produced here; only app.py calls these functions.
"""

import json

import pandas as pd
import numpy as np


def _validate_posts(df: pd.DataFrame) -> list[str]:
    required = {"post_id", "post_date", "caption", "likes", "comments_count", "shares", "saves"}
    missing = required - set(df.columns)
    if missing:
        return [f"Missing required columns: {', '.join(sorted(missing))}"]
    return []


def _validate_comments(df: pd.DataFrame) -> list[str]:
    required = {"post_id", "comment_text"}
    missing = required - set(df.columns)
    if missing:
        return [f"Missing required columns: {', '.join(sorted(missing))}"]
    return []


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
    df["save_rate"] = (df["saves"] / (df["likes"] + 1) * 100).round(2)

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


def load_tiktok_export(file_obj) -> tuple[pd.DataFrame, list[str]]:
    """
    Load posts from TikTok's official data export file (user_data_tiktok.json).

    Reads Post > Posts > VideoList and maps available fields to the posts schema.
    Note: TikTok's export does not include comments_count, shares, or views —
    those columns will be 0, and engagement_rate will be unavailable.
    """
    try:
        raw = json.load(file_obj)
    except Exception as e:
        return pd.DataFrame(), [f"Could not parse JSON: {e}"]

    try:
        video_list = raw["Post"]["Posts"]["VideoList"]
    except (KeyError, TypeError):
        return pd.DataFrame(), [
            "Unexpected file structure. Expected Post > Posts > VideoList. "
            "Make sure you're uploading the TikTok data export file (user_data_tiktok.json)."
        ]

    if not video_list:
        return pd.DataFrame(), ["No posts found in the export file."]

    rows = []
    for i, v in enumerate(video_list):
        dt = pd.to_datetime(v.get("Date", ""), errors="coerce")
        title = str(v.get("Title", "") or "")
        hashtags = " ".join(w for w in title.split() if w.startswith("#"))
        rows.append(
            {
                "post_id": f"post_{i + 1:04d}",
                "post_date": dt.strftime("%Y-%m-%d") if pd.notna(dt) else "",
                "post_time": dt.strftime("%H:%M") if pd.notna(dt) else "12:00",
                "caption": title,
                "hashtags": hashtags,
                "likes": int(v.get("Likes") or 0),
                "comments_count": 0,
                "shares": 0,
                "saves": int(v.get("NumberOfCollections") or 0),
                "views": 0,
                "sound": str(v.get("Sound") or ""),
                "location": str(v.get("Location") or ""),
                "ocr_text": "",
                "category": "",
            }
        )

    df = pd.DataFrame(rows)
    df = _coerce_posts(df)
    df = compute_engagement(df)
    return df, []


# ── CSV loaders (used for sample data only) ────────────────────────────────────

def _load_posts_csv(file_obj) -> tuple[pd.DataFrame, list[str]]:
    try:
        df = pd.read_csv(file_obj)
    except Exception as e:
        return pd.DataFrame(), [f"Could not read file: {e}"]
    errors = _validate_posts(df)
    if errors:
        return df, errors
    df = _coerce_posts(df)
    df = compute_engagement(df)
    return df, []


def _load_comments_csv(file_obj) -> tuple[pd.DataFrame, list[str]]:
    try:
        df = pd.read_csv(file_obj)
    except Exception as e:
        return pd.DataFrame(), [f"Could not read file: {e}"]
    errors = _validate_comments(df)
    if errors:
        return df, errors
    df = _coerce_comments(df)
    return df, []
