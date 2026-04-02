"""
charts.py — Centralized Plotly figure factory.
All chart-creation logic lives here; pages call these functions and pass the result to st.plotly_chart().
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PRIMARY = "#00f2ea"   # TikTok teal
SECONDARY = "#ff0050"  # TikTok red


# ── Overview ───────────────────────────────────────────────────────────────────

def interactions_over_time(df: pd.DataFrame) -> go.Figure:
    """Line chart: total interactions (likes + saves) over post date."""
    plot_df = df.dropna(subset=["post_date"]).sort_values("post_date")
    fig = px.line(
        plot_df,
        x="post_date",
        y="total_interactions",
        hover_data={"caption": True, "likes": True, "saves": True},
        labels={"post_date": "Date", "total_interactions": "Total Interactions (likes + saves)"},
        title="Total Interactions Over Time",
    )
    fig.update_traces(line_color=PRIMARY, mode="lines+markers", marker_size=5)
    fig.update_layout(hovermode="x unified")
    return fig


def monthly_interactions_bar(df: pd.DataFrame) -> go.Figure:
    """Bar chart: total interactions by month."""
    if "month" not in df.columns:
        return go.Figure()
    monthly = df.groupby("month")["total_interactions"].sum().reset_index().sort_values("month")
    fig = px.bar(
        monthly,
        x="month",
        y="total_interactions",
        labels={"month": "Month", "total_interactions": "Total Interactions"},
        title="Total Interactions by Month",
        color_discrete_sequence=[PRIMARY],
    )
    return fig


def likes_vs_saves_pie(df: pd.DataFrame) -> go.Figure:
    """Donut chart: breakdown of likes vs saves."""
    totals = {"Likes": int(df["likes"].sum()), "Saves": int(df["saves"].sum())}
    fig = go.Figure(
        go.Pie(
            labels=list(totals.keys()),
            values=list(totals.values()),
            hole=0.45,
            marker_colors=[PRIMARY, SECONDARY],
        )
    )
    fig.update_layout(title="Likes vs Saves")
    return fig


# ── Content Resonance ──────────────────────────────────────────────────────────

def likes_vs_saves_scatter(df: pd.DataFrame) -> go.Figure:
    """
    Scatter: likes (x) vs saves (y) per post.
    A diagonal y=x reference line separates 'keeper' posts (above) from 'viral' posts (below).
    """
    plot_df = df.copy()
    plot_df["label"] = plot_df["caption"].str[:50] + "…"

    max_val = max(plot_df["likes"].max(), plot_df["saves"].max(), 1)

    fig = px.scatter(
        plot_df,
        x="likes",
        y="saves",
        hover_data={"label": True, "likes": True, "saves": True, "caption": False},
        labels={"likes": "Likes", "saves": "Saves"},
        title="Likes vs Saves per Post",
        color_discrete_sequence=[PRIMARY],
    )
    # Add diagonal reference line (saves = likes)
    fig.add_shape(
        type="line",
        x0=0, y0=0, x1=max_val, y1=max_val,
        line=dict(color="rgba(255,255,255,0.3)", dash="dash"),
    )
    fig.add_annotation(
        x=max_val * 0.85, y=max_val * 0.95,
        text="saves = likes",
        showarrow=False,
        font=dict(color="rgba(255,255,255,0.4)", size=11),
    )
    fig.update_layout(hovermode="closest")
    return fig


def save_rate_histogram(df: pd.DataFrame) -> go.Figure:
    """Histogram of save rate (saves / likes) across posts."""
    rates = df["save_rate"].dropna()
    fig = px.histogram(
        x=rates,
        nbins=30,
        labels={"x": "Save Rate (saves per like, %)"},
        title="Save Rate Distribution",
        color_discrete_sequence=[SECONDARY],
    )
    fig.update_layout(showlegend=False)
    return fig


def top_posts_bar(df: pd.DataFrame, n: int = 10, by: str = "total_interactions", ascending: bool = False) -> go.Figure:
    """Horizontal bar chart of top or bottom n posts."""
    metric = by if by in df.columns else "total_interactions"
    ylabel = {
        "total_interactions": "Total Interactions",
        "likes": "Likes",
        "saves": "Saves",
        "save_rate": "Save Rate (%)",
    }.get(metric, metric)

    valid = df[df["total_interactions"] > 0].copy() if ascending else df.copy()
    sorted_df = valid.nsmallest(n, metric) if ascending else valid.nlargest(n, metric)
    sorted_df = sorted_df.copy()
    sorted_df["label"] = sorted_df["caption"].str[:55] + "…"

    title = f"Bottom {n} Posts by {ylabel}" if ascending else f"Top {n} Posts by {ylabel}"
    color = SECONDARY if ascending else PRIMARY

    fig = px.bar(
        sorted_df,
        x=metric,
        y="label",
        orientation="h",
        labels={metric: ylabel, "label": ""},
        title=title,
        color_discrete_sequence=[color],
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending" if not ascending else "total descending"})
    return fig


# ── Topic Analysis ─────────────────────────────────────────────────────────────

def ngrams_bar(items: list[tuple[str, int]], title: str, color: str = PRIMARY) -> go.Figure:
    """Horizontal bar chart for word/phrase frequency data."""
    if not items:
        return go.Figure().update_layout(title=title)
    phrases, counts = zip(*items)
    fig = px.bar(
        x=list(counts),
        y=list(phrases),
        orientation="h",
        labels={"x": "Occurrences", "y": ""},
        title=title,
        color_discrete_sequence=[color],
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return fig


def caption_length_scatter(df: pd.DataFrame) -> go.Figure:
    """Scatter: caption length (chars) vs total interactions."""
    plot_df = df.copy()
    plot_df["caption_length"] = plot_df["caption"].str.len()
    plot_df["label"] = plot_df["caption"].str[:50] + "…"
    fig = px.scatter(
        plot_df,
        x="caption_length",
        y="total_interactions",
        hover_data={"label": True, "likes": True, "saves": True, "caption": False},
        labels={"caption_length": "Caption Length (characters)", "total_interactions": "Total Interactions"},
        title="Caption Length vs Total Interactions",
        color_discrete_sequence=[PRIMARY],
    )
    return fig


# ── Posting Strategy ───────────────────────────────────────────────────────────

def posting_heatmap(pivot_df: pd.DataFrame) -> go.Figure:
    """Heatmap: day of week (y) vs hour of day (x) → avg total interactions."""
    if pivot_df.empty:
        return go.Figure().update_layout(title="Not enough timing data")

    fig = go.Figure(
        go.Heatmap(
            z=pivot_df.values,
            x=[f"{h}:00" for h in pivot_df.columns],
            y=pivot_df.index.tolist(),
            colorscale="Teal",
            hoverongaps=False,
            hovertemplate="Day: %{y}<br>Hour: %{x}<br>Avg Interactions: %{z:.1f}<extra></extra>",
        )
    )
    fig.update_layout(
        title="Avg Interactions by Day & Hour",
        xaxis_title="Hour of Day",
        yaxis_title="Day of Week",
        yaxis={"autorange": "reversed"},
    )
    return fig


def day_of_week_bar(df: pd.DataFrame) -> go.Figure:
    """Bar chart: avg total interactions by day of week."""
    if "day_of_week" not in df.columns:
        return go.Figure()

    DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    agg = df.groupby("day_of_week")["total_interactions"].mean().round(2).reset_index()
    agg["day_of_week"] = pd.Categorical(agg["day_of_week"], categories=DAY_ORDER, ordered=True)
    agg = agg.sort_values("day_of_week")

    fig = px.bar(
        agg,
        x="day_of_week",
        y="total_interactions",
        labels={"day_of_week": "Day of Week", "total_interactions": "Avg Interactions"},
        title="Avg Interactions by Day of Week",
        color_discrete_sequence=[PRIMARY],
    )
    return fig


def hour_of_day_bar(df: pd.DataFrame) -> go.Figure:
    """Bar chart: avg total interactions by hour of day."""
    if "hour" not in df.columns:
        return go.Figure()

    agg = df.groupby("hour")["total_interactions"].mean().round(2).reset_index().sort_values("hour")
    agg["hour_label"] = agg["hour"].apply(lambda h: f"{h % 12 or 12}{'am' if h < 12 else 'pm'}")

    fig = px.bar(
        agg,
        x="hour_label",
        y="total_interactions",
        labels={"hour_label": "Hour of Day", "total_interactions": "Avg Interactions"},
        title="Avg Interactions by Hour of Day",
        color_discrete_sequence=[SECONDARY],
    )
    return fig


# ── Audio Trends ───────────────────────────────────────────────────────────────

def audio_performance_bar(audio_df: pd.DataFrame, n: int = 15) -> go.Figure:
    """Bar chart: top sounds by avg total interactions."""
    if audio_df.empty:
        return go.Figure().update_layout(title="No audio data")

    plot_df = audio_df.head(n).copy()
    plot_df["label"] = plot_df["sound"].str[:50]

    fig = px.bar(
        plot_df,
        x="avg_total_interactions",
        y="label",
        orientation="h",
        text="uses",
        labels={"avg_total_interactions": "Avg Interactions", "label": "Sound"},
        title=f"Top {n} Sounds by Avg Interactions",
        color_discrete_sequence=[PRIMARY],
    )
    fig.update_traces(texttemplate="%{text}x used", textposition="outside")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return fig


def hashtag_performance_bar(hashtag_df: pd.DataFrame, n: int = 15) -> go.Figure:
    """Bar chart: top hashtags by avg total interactions."""
    if hashtag_df.empty:
        return go.Figure().update_layout(title="No hashtag data available")

    plot_df = hashtag_df.head(n)
    fig = px.bar(
        plot_df,
        x="avg_total_interactions",
        y="hashtag",
        orientation="h",
        text="uses",
        labels={"avg_total_interactions": "Avg Interactions", "hashtag": "Hashtag"},
        title=f"Top {n} Hashtags by Avg Interactions",
        color_discrete_sequence=[PRIMARY],
    )
    fig.update_traces(texttemplate="%{text}x used", textposition="outside")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return fig
