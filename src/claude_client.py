"""
claude_client.py — All Claude API prompt builders and the API call wrapper.
Claude always receives aggregated summaries, never raw CSV rows.
"""

import hashlib
import json
import pandas as pd
from typing import Optional


MODEL = "claude-sonnet-4-6"
MAX_TOKENS_STRATEGY = 1500
MAX_TOKENS_IDEAS = 2500
MAX_TOKENS_COMMENTS = 1500


def _hash(data: str) -> str:
    return hashlib.md5(data.encode()).hexdigest()[:12]


def call_claude(prompt: str, system: str, api_key: str, max_tokens: int = 1500) -> tuple[str, str]:
    """
    Call the Claude API with a user prompt and system prompt.
    Returns (response_text, error_message). error_message is empty on success.
    """
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text, ""
    except Exception as e:
        return "", str(e)


# ── Prompt 1: Strategy Analysis ────────────────────────────────────────────────

def build_strategy_prompt(df: pd.DataFrame, comments_df: Optional[pd.DataFrame] = None) -> tuple[str, str, str]:
    """
    Build system + user prompt for account strategy analysis.
    Returns (system, user_prompt, cache_key).
    """
    from src.metrics import kpi_summary, best_posting_windows

    kpis = kpi_summary(df)
    windows = best_posting_windows(df, top_n=3)
    best_window = ", ".join([f"{w['day']} at {w['hour_display']}" for w in windows]) or "insufficient data"

    # Top 5 posts
    metric = "engagement_rate" if df["engagement_rate"].notna().any() else "total_interactions"
    top5 = df.nlargest(5, metric)[["post_id", "caption", "likes", "comments_count", "shares", "saves", metric]]
    top5_str = top5.to_string(index=False)

    # Bottom 5
    bot5 = df[df["total_interactions"] > 0].nsmallest(5, metric)[
        ["post_id", "caption", "likes", "comments_count", metric]
    ]
    bot5_str = bot5.to_string(index=False)

    # Sentiment summary
    sentiment_note = ""
    if comments_df is not None and "sentiment_label" in comments_df.columns:
        counts = comments_df["sentiment_label"].value_counts(normalize=True) * 100
        sentiment_note = (
            f"\nSENTIMENT BREAKDOWN:\n"
            + "\n".join([f"  {k}: {v:.1f}%" for k, v in counts.items()])
        )

    system = (
        "You are a TikTok content strategy expert. "
        "The creator posts static image posts with on-image questions to drive audience debate and comments "
        "(e.g., 'What are your opinions on Chile's triple dipper?'). "
        "Your analysis must be specific, data-driven, and directly actionable. "
        "Format your response in clean markdown with headers and bullet points."
    )

    user = f"""Analyze this TikTok account's performance and provide strategic insights.

ACCOUNT SUMMARY:
- Total posts analyzed: {kpis['total_posts']}
- Date range: {df['post_date'].min().strftime('%b %d, %Y')} – {df['post_date'].max().strftime('%b %d, %Y')}
- Average engagement rate: {f"{kpis['avg_engagement_rate']:.2f}%" if kpis['avg_engagement_rate'] else 'N/A (no view data)'}
- Best engagement rate: {f"{kpis['best_engagement_rate']:.2f}%" if kpis['best_engagement_rate'] else 'N/A'}
- Total interactions: {kpis['total_interactions']:,}
- Best posting windows: {best_window}
- Most used hashtag: {kpis['most_used_hashtag']}

TOP 5 PERFORMING POSTS:
{top5_str}

BOTTOM 5 PERFORMING POSTS:
{bot5_str}
{sentiment_note}

Please provide:
## 3 Strengths to Double Down On
What specific patterns in the top posts should this creator replicate more?

## 2 Patterns to Avoid
What do the bottom posts have in common that the creator should stop doing?

## Content Pillar Recommendation
What is the single clearest content strategy insight from this data? Be specific.

## Recommended Posting Schedule
Based on the best performing windows, what cadence and timing should the creator follow?

## Audience Persona
Based on the engagement patterns and top posts, describe who this audience is in 2-3 sentences.
"""
    cache_key = _hash(user)
    return system, user, cache_key


# ── Prompt 2: Post Idea Generator ─────────────────────────────────────────────

def build_ideas_prompt(
    df: pd.DataFrame,
    topic: str,
    tone: str,
    num_ideas: int = 10,
) -> tuple[str, str, str]:
    """
    Build system + user prompt for generating post ideas.
    Returns (system, user_prompt, cache_key).
    """
    # Extract best-performing content patterns from captions
    metric = "engagement_rate" if df["engagement_rate"].notna().any() else "total_interactions"
    top_captions = df.nlargest(5, metric)["caption"].tolist()
    patterns_str = "\n".join([f"- {c}" for c in top_captions])

    # Best hashtags
    from collections import Counter
    top_hashtags = []
    for raw in df["hashtags"].dropna():
        top_hashtags.extend([t for t in str(raw).split() if t.startswith("#")])
    popular_tags = [tag for tag, _ in Counter(top_hashtags).most_common(8)]
    tags_str = " ".join(popular_tags)

    system = (
        "You are a creative TikTok content strategist specializing in engagement-first "
        "static image posts. The creator's posts use on-image text (usually a question or "
        "bold opinion statement) to drive viewer comments. Keep ideas opinionated, "
        "culturally relevant, and designed to spark debate or personal response."
    )

    user = f"""Generate {num_ideas} original TikTok post ideas.

TOPIC: {topic}
TONE: {tone}

BEST PERFORMING CAPTIONS FROM THIS ACCOUNT (for pattern reference):
{patterns_str}

POPULAR HASHTAGS FROM THIS ACCOUNT:
{tags_str}

For each idea, provide EXACTLY this format:

**Idea [number]**
- ON_IMAGE_TEXT: [The question or statement shown on the image — under 12 words, punchy]
- CAPTION: [2-sentence caption with context and call-to-action — under 150 characters]
- HASHTAGS: [5 relevant hashtags]
- WHY_IT_WORKS: [One sentence explaining what engagement mechanic this triggers]

---
"""
    cache_key = _hash(f"{topic}_{tone}_{num_ideas}_{df['post_id'].iloc[0] if len(df) > 0 else ''}")
    return system, user, cache_key


# ── Prompt 3: Comment Response Insights ───────────────────────────────────────

def build_comment_insights_prompt(
    df: pd.DataFrame,
    comments_df: pd.DataFrame,
    n_comments: int = 50,
) -> tuple[str, str, str]:
    """
    Build system + user prompt for comment-based audience analysis.
    Returns (system, user_prompt, cache_key).
    """
    # Top n comments by likes
    top_comments = comments_df.nlargest(n_comments, "likes_on_comment")

    # Add post topic context
    post_captions = dict(zip(df["post_id"], df["caption"]))
    lines = []
    for _, row in top_comments.iterrows():
        topic = post_captions.get(row["post_id"], row["post_id"])[:50]
        lines.append(f"[{topic}] {row['comment_text']}")
    comments_str = "\n".join(lines[:n_comments])

    system = (
        "You are an audience research analyst specializing in social media. "
        "Identify patterns, themes, desires, and recurring interests from a comment section. "
        "Be specific — cite actual phrases or patterns you see. "
        "Format your response in clean markdown."
    )

    user = f"""Analyze these {len(lines)} top-liked comments from a TikTok creator's posts.
The creator posts opinion/debate-style static image posts.

COMMENTS (format: [post topic] comment text):
{comments_str}

Please provide:

## Top 3 Themes Your Audience Cares About
What topics or subjects keep coming up? What do they have strong opinions about?

## Top 3 Questions or Curiosities
What is your audience curious about? What are they asking you or each other?

## Emotional Tone Analysis
What emotions are driving engagement? What does this reveal about content strategy?

## 2 Direct Content Ideas From These Comments
Specific post ideas directly inspired by what you see in the comment section.

## Audience Self-Description
Based on how they write and what they talk about, describe this audience in 2-3 sentences.
"""
    cache_key = _hash(comments_str[:500])
    return system, user, cache_key
