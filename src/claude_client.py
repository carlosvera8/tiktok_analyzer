"""
claude_client.py — All Claude API prompt builders and the API call wrapper.
Claude always receives aggregated summaries, never raw data rows.
"""

import hashlib
import pandas as pd
from typing import Optional


MODEL = "claude-sonnet-4-6"
MAX_TOKENS_STRATEGY = 1500
MAX_TOKENS_IDEAS = 2500
MAX_TOKENS_TOPICS = 1500


def _hash(data: str) -> str:
    return hashlib.md5(data.encode()).hexdigest()[:12]


def call_claude(prompt: str, system: str, api_key: str, max_tokens: int = 1500) -> tuple[str, str]:
    """
    Call the Claude API. Returns (response_text, error_message).
    error_message is empty on success.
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

def build_strategy_prompt(df: pd.DataFrame) -> tuple[str, str, str]:
    """
    Build system + user prompt for account strategy analysis based on likes/saves data.
    Returns (system, user_prompt, cache_key).
    """
    from src.metrics import kpi_summary, best_posting_windows, audio_performance

    kpis = kpi_summary(df)
    windows = best_posting_windows(df, top_n=3)
    best_window = ", ".join([f"{w['day']} at {w['hour_display']}" for w in windows]) or "insufficient data"

    # Top 5 posts by total interactions
    top5 = df.nlargest(5, "total_interactions")[["caption", "likes", "saves", "total_interactions", "sound"]]
    top5_str = top5.to_string(index=False)

    # Bottom 5 posts (with at least 1 interaction)
    bot5 = df[df["total_interactions"] > 0].nsmallest(5, "total_interactions")[["caption", "likes", "saves"]]
    bot5_str = bot5.to_string(index=False)

    # Top sounds
    audio_df = audio_performance(df, min_uses=2)
    if not audio_df.empty:
        top_sounds = audio_df.head(5)[["sound", "uses", "avg_likes", "avg_saves"]].to_string(index=False)
    else:
        top_sounds = "No repeated sounds found."

    # Save rate insight
    high_save = df[df["save_rate"] > df["save_rate"].median()].shape[0]
    pct_high_save = round(high_save / len(df) * 100, 1) if len(df) > 0 else 0

    system = (
        "You are a TikTok content strategy expert. "
        "The creator posts static image posts — typically a question or opinion statement "
        "displayed as on-image text to drive viewer engagement. "
        "The account data only includes likes and saves (no views or comments available). "
        "Your analysis must be specific, data-driven, and directly actionable. "
        "Format your response in clean markdown with headers and bullet points."
    )

    user = f"""Analyze this TikTok account's performance and provide strategic insights.

ACCOUNT SUMMARY:
- Total posts analyzed: {kpis['total_posts']}
- Date range: {df['post_date'].min().strftime('%b %d, %Y')} – {df['post_date'].max().strftime('%b %d, %Y')}
- Total likes: {kpis['total_likes']:,}
- Total saves: {kpis['total_saves']:,}
- Avg save rate: {f"{kpis['avg_save_rate']:.1f}%" if kpis['avg_save_rate'] else 'N/A'}
- Posts with above-median save rate: {pct_high_save}%
- Best posting windows: {best_window}
- Most used hashtag: {kpis['most_used_hashtag']}

TOP 5 PERFORMING POSTS (by total interactions):
{top5_str}

BOTTOM 5 PERFORMING POSTS:
{bot5_str}

TOP SOUNDS BY AVG INTERACTIONS:
{top_sounds}

Please provide:
## 3 Strengths to Double Down On
What specific patterns in the top posts should this creator replicate more?

## 2 Patterns to Avoid
What do the bottom posts have in common? What should the creator stop doing?

## Content Resonance Insight
What does the saves vs likes data reveal? Are people saving this content for reference, or just liking it in the moment?

## Recommended Posting Schedule
Based on the best performing windows, what cadence and timing should the creator follow?

## Audience Persona
Based on the top-performing posts and what they save, describe who this audience is in 2-3 sentences.
"""
    cache_key = _hash(user)
    return system, user, cache_key


# ── Prompt 2: Post Idea Generator ─────────────────────────────────────────────

def build_ideas_prompt(df: pd.DataFrame, topic: str, tone: str, num_ideas: int = 10) -> tuple[str, str, str]:
    """
    Build system + user prompt for generating post ideas.
    Returns (system, user_prompt, cache_key).
    """
    from collections import Counter

    top_captions = df.nlargest(5, "total_interactions")["caption"].tolist()
    patterns_str = "\n".join([f"- {c}" for c in top_captions])

    all_tags = []
    for raw in df["hashtags"].dropna():
        all_tags.extend([t for t in str(raw).split() if t.startswith("#")])
    tags_str = " ".join([tag for tag, _ in Counter(all_tags).most_common(8)])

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


# ── Prompt 3: Topic Analysis ───────────────────────────────────────────────────

def build_topic_analysis_prompt(df: pd.DataFrame) -> tuple[str, str, str]:
    """
    Build system + user prompt for caption topic/pattern analysis.
    Returns (system, user_prompt, cache_key).
    """
    from src.metrics import caption_ngrams

    # High vs low save rate posts
    median_saves = df["saves"].median()
    high_save = df[df["saves"] > median_saves].nlargest(20, "saves")
    low_save = df[df["saves"] <= median_saves].nsmallest(20, "saves")

    high_captions = "\n".join([f"- {c}" for c in high_save["caption"].tolist()])
    low_captions = "\n".join([f"- {c}" for c in low_save["caption"].tolist()])

    # Top words across all captions
    top_words = caption_ngrams(df, n=20, ngram=1)
    top_bigrams = caption_ngrams(df, n=10, ngram=2)
    words_str = ", ".join([w for w, _ in top_words])
    bigrams_str = ", ".join([b for b, _ in top_bigrams])

    # Question vs statement ratio
    question_count = df["caption"].str.contains(r"\?", na=False).sum()
    pct_questions = round(question_count / len(df) * 100, 1)

    system = (
        "You are a content analyst specializing in social media performance patterns. "
        "Analyze TikTok caption data to identify what topics, framing, and language "
        "drive more saves and engagement. Be specific about what patterns you see. "
        "Format your response in clean markdown."
    )

    user = f"""Analyze caption patterns for this TikTok account.

OVERVIEW:
- Total posts: {len(df)}
- {pct_questions}% of posts use a question format (contain '?')
- Most frequent words across all captions: {words_str}
- Most frequent 2-word phrases: {bigrams_str}

HIGH-SAVE CAPTIONS (above median saves):
{high_captions}

LOW-SAVE CAPTIONS (at or below median saves):
{low_captions}

Please provide:
## Topic Patterns That Drive Saves
What themes, subjects, or framing appear most in the high-save posts? Be specific.

## Topics to Reconsider
What do the low-save posts have in common? What topics or framings don't resonate?

## Question vs Statement Analysis
Given that {pct_questions}% of posts are questions, what does the data suggest about which format works better?

## Language & Framing Recommendations
What specific words, phrases, or structures should this creator use more (or less) based on the patterns?

## 3 Untapped Topic Ideas
Based on the existing content themes and what performs well, suggest 3 topic areas the creator hasn't explored yet.
"""
    cache_key = _hash(high_captions[:300] + low_captions[:300])
    return system, user, cache_key
