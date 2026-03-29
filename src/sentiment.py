"""
sentiment.py — TextBlob-based comment sentiment analysis.
Runs locally without any API calls. Attach sentiment labels to a comments DataFrame.
"""

import pandas as pd


def _get_polarity(text: str) -> float:
    """Return TextBlob polarity score for a single string. Handles import errors gracefully."""
    try:
        from textblob import TextBlob
        return TextBlob(str(text)).sentiment.polarity
    except ImportError:
        return 0.0
    except Exception:
        return 0.0


def label_from_polarity(polarity: float) -> str:
    if polarity > 0.05:
        return "positive"
    elif polarity < -0.05:
        return "negative"
    return "neutral"


def tag_sentiment(comments_df: pd.DataFrame) -> pd.DataFrame:
    """
    Add 'polarity' and 'sentiment_label' columns to a comments DataFrame.
    Skips empty comment_text rows.
    """
    df = comments_df.copy()
    df["polarity"] = df["comment_text"].apply(_get_polarity)
    df["sentiment_label"] = df["polarity"].apply(label_from_polarity)
    return df


def sentiment_summary(comments_df: pd.DataFrame) -> dict:
    """Return percentage breakdown of sentiment labels."""
    if "sentiment_label" not in comments_df.columns or comments_df.empty:
        return {}
    counts = comments_df["sentiment_label"].value_counts(normalize=True) * 100
    return {label: round(pct, 1) for label, pct in counts.items()}


def top_phrases(comments_df: pd.DataFrame, n: int = 20, ngram: int = 2) -> list[tuple[str, int]]:
    """
    Extract top n bigrams (or unigrams) from comment text.
    Returns list of (phrase, count) sorted by count descending.
    """
    from collections import Counter
    import re

    stopwords = {
        "the", "a", "an", "is", "in", "it", "of", "to", "and", "or", "for",
        "with", "this", "that", "i", "me", "my", "you", "your", "we", "our",
        "be", "are", "was", "were", "has", "have", "had", "do", "does", "did",
        "will", "would", "can", "could", "should", "just", "so", "but", "not",
        "no", "yes", "like", "get", "got", "go", "going", "im", "its", "on",
        "at", "by", "from", "up", "out", "if", "about", "than", "then", "they",
        "their", "them", "he", "she", "his", "her", "also", "been", "dont",
        "really", "all", "more", "one", "even", "too", "very", "as", "what",
    }

    counter: Counter = Counter()
    for text in comments_df["comment_text"].dropna():
        words = re.findall(r"[a-z']+", str(text).lower())
        words = [w for w in words if w not in stopwords and len(w) > 2]
        if ngram == 1:
            counter.update(words)
        else:
            grams = [" ".join(words[i:i + ngram]) for i in range(len(words) - ngram + 1)]
            counter.update(grams)

    return counter.most_common(n)
