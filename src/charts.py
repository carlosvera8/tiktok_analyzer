"""
charts.py — Centralized Plotly figure factory.
All chart-creation logic lives here; pages call these functions and pass the result to st.plotly_chart().
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Consistent color palette
COLORS = px.colors.qualitative.Set2
PRIMARY = "#00f2ea"   # TikTok teal
SECONDARY = "#ff0050"  # TikTok red


def engagement_over_time(df: pd.DataFrame) -> go.Figure:
    """Line chart: engagement rate over post date."""
    plot_df = df.dropna(subset=["post_date"]).sort_values("post_date")
    metric = "engagement_rate" if plot_df["engagement_rate"].notna().any() else "total_interactions"
    ylabel = "Engagement Rate (%)" if metric == "engagement_rate" else "Total Interactions"

    fig = px.line(
        plot_df,
        x="post_date",
        y=metric,
        hover_data={"caption": True, "post_id": True, metric: ":.2f"},
        labels={"post_date": "Date", metric: ylabel},
        title="Engagement Over Time",
    )
    fig.update_traces(line_color=PRIMARY, mode="lines+markers", marker_size=5)
    fig.update_layout(hovermode="x unified")
    return fig


def monthly_interactions_bar(df: pd.DataFrame) -> go.Figure:
    """Bar chart: total interactions by month."""
    if "month" not in df.columns:
        return go.Figure()
    monthly = df.groupby("month")["total_interactions"].sum().reset_index()
    monthly = monthly.sort_values("month")

    fig = px.bar(
        monthly,
        x="month",
        y="total_interactions",
        labels={"month": "Month", "total_interactions": "Total Interactions"},
        title="Total Interactions by Month",
        color_discrete_sequence=[PRIMARY],
    )
    return fig


def interaction_breakdown_pie(df: pd.DataFrame) -> go.Figure:
    """Donut chart: breakdown of interaction types."""
    totals = {
        "Likes": int(df["likes"].sum()),
        "Comments": int(df["comments_count"].sum()),
        "Shares": int(df["shares"].sum()),
        "Saves": int(df["saves"].sum()),
    }
    fig = go.Figure(
        go.Pie(
            labels=list(totals.keys()),
            values=list(totals.values()),
            hole=0.45,
            marker_colors=[PRIMARY, SECONDARY, "#ffeb3b", "#4caf50"],
        )
    )
    fig.update_layout(title="Interaction Type Breakdown")
    return fig


def views_vs_engagement_scatter(df: pd.DataFrame) -> go.Figure:
    """Scatter: views vs engagement rate, sized by saves."""
    plot_df = df[df["views"] > 0].copy()
    if plot_df.empty:
        return go.Figure().update_layout(title="No view data available")

    fig = px.scatter(
        plot_df,
        x="views",
        y="engagement_rate",
        size="saves",
        hover_data={"post_id": True, "caption": True, "likes": True},
        labels={"views": "Views", "engagement_rate": "Engagement Rate (%)", "saves": "Saves"},
        title="Views vs Engagement Rate (bubble = saves)",
        color_discrete_sequence=[PRIMARY],
    )
    return fig


def top_posts_bar(df: pd.DataFrame, n: int = 10, ascending: bool = False) -> go.Figure:
    """Horizontal bar chart of top or bottom n posts by engagement."""
    metric = "engagement_rate" if df["engagement_rate"].notna().any() else "total_interactions"
    ylabel = "Engagement Rate (%)" if metric == "engagement_rate" else "Total Interactions"

    valid = df[df["total_interactions"] > 0].copy() if ascending else df.copy()
    sorted_df = valid.nsmallest(n, metric) if ascending else valid.nlargest(n, metric)

    # Truncate captions for display
    sorted_df = sorted_df.copy()
    sorted_df["label"] = sorted_df["caption"].str[:60] + "…"

    title = f"Bottom {n} Posts" if ascending else f"Top {n} Posts"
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


def hashtag_performance_bar(hashtag_df: pd.DataFrame, n: int = 15) -> go.Figure:
    """Bar chart: top hashtags by avg engagement rate."""
    if hashtag_df.empty:
        return go.Figure().update_layout(title="No hashtag data available")

    plot_df = hashtag_df.head(n)
    metric = "avg_engagement_rate" if "avg_engagement_rate" in plot_df.columns else "avg_total_interactions"
    ylabel = "Avg Engagement Rate (%)" if "avg_engagement_rate" in plot_df.columns else "Avg Interactions"

    fig = px.bar(
        plot_df,
        x=metric,
        y="hashtag",
        orientation="h",
        text="uses",
        labels={metric: ylabel, "hashtag": "Hashtag", "uses": "Uses"},
        title=f"Top {n} Hashtags by Avg Engagement",
        color_discrete_sequence=[PRIMARY],
    )
    fig.update_traces(texttemplate="%{text}x used", textposition="outside")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return fig


def posting_heatmap(pivot_df: pd.DataFrame) -> go.Figure:
    """
    Heatmap: day of week (y) vs hour of day (x) → avg engagement.
    pivot_df should come from metrics.posting_heatmap_data().
    """
    if pivot_df.empty:
        return go.Figure().update_layout(title="Not enough timing data")

    fig = go.Figure(
        go.Heatmap(
            z=pivot_df.values,
            x=[f"{h}:00" for h in pivot_df.columns],
            y=pivot_df.index.tolist(),
            colorscale="Teal",
            hoverongaps=False,
            hovertemplate="Day: %{y}<br>Hour: %{x}<br>Avg Engagement: %{z:.2f}%<extra></extra>",
        )
    )
    fig.update_layout(
        title="Engagement by Day & Hour (best time to post)",
        xaxis_title="Hour of Day",
        yaxis_title="Day of Week",
        yaxis={"autorange": "reversed"},
    )
    return fig


def day_of_week_bar(df: pd.DataFrame) -> go.Figure:
    """Bar chart: avg engagement by day of week."""
    if "day_of_week" not in df.columns:
        return go.Figure()

    DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    metric = "engagement_rate" if df["engagement_rate"].notna().any() else "total_interactions"
    ylabel = "Avg Engagement Rate (%)" if metric == "engagement_rate" else "Avg Interactions"

    agg = df.groupby("day_of_week")[metric].mean().round(2).reset_index()
    agg["day_of_week"] = pd.Categorical(agg["day_of_week"], categories=DAY_ORDER, ordered=True)
    agg = agg.sort_values("day_of_week")

    fig = px.bar(
        agg,
        x="day_of_week",
        y=metric,
        labels={"day_of_week": "Day of Week", metric: ylabel},
        title="Avg Engagement by Day of Week",
        color_discrete_sequence=[PRIMARY],
    )
    return fig


def hour_of_day_bar(df: pd.DataFrame) -> go.Figure:
    """Bar chart: avg engagement by hour of day."""
    if "hour" not in df.columns:
        return go.Figure()

    metric = "engagement_rate" if df["engagement_rate"].notna().any() else "total_interactions"
    ylabel = "Avg Engagement Rate (%)" if metric == "engagement_rate" else "Avg Interactions"

    agg = df.groupby("hour")[metric].mean().round(2).reset_index()
    agg = agg.sort_values("hour")
    agg["hour_label"] = agg["hour"].apply(
        lambda h: f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"
    )

    fig = px.bar(
        agg,
        x="hour_label",
        y=metric,
        labels={"hour_label": "Hour of Day", metric: ylabel},
        title="Avg Engagement by Hour of Day",
        color_discrete_sequence=[SECONDARY],
    )
    return fig


def sentiment_pie(comments_df: pd.DataFrame) -> go.Figure:
    """Donut chart: positive / neutral / negative comment breakdown."""
    if "sentiment_label" not in comments_df.columns:
        return go.Figure().update_layout(title="Sentiment data not available")

    counts = comments_df["sentiment_label"].value_counts()
    fig = go.Figure(
        go.Pie(
            labels=counts.index.tolist(),
            values=counts.values.tolist(),
            hole=0.45,
            marker_colors=["#4caf50", "#ffeb3b", SECONDARY],
        )
    )
    fig.update_layout(title="Comment Sentiment Distribution")
    return fig


def sentiment_over_time(df: pd.DataFrame, comments_df: pd.DataFrame) -> go.Figure:
    """Area chart: sentiment breakdown over post dates."""
    if "sentiment_label" not in comments_df.columns or "post_date" not in df.columns:
        return go.Figure()

    merged = comments_df.merge(df[["post_id", "post_date"]], on="post_id", how="left")
    merged = merged.dropna(subset=["post_date"])
    merged["month"] = merged["post_date"].dt.to_period("M").astype(str)

    pivot = (
        merged.groupby(["month", "sentiment_label"])
        .size()
        .reset_index(name="count")
        .pivot(index="month", columns="sentiment_label", values="count")
        .fillna(0)
    )

    fig = go.Figure()
    colors = {"positive": "#4caf50", "neutral": "#ffeb3b", "negative": SECONDARY}
    for label in ["positive", "neutral", "negative"]:
        if label in pivot.columns:
            fig.add_trace(
                go.Scatter(
                    x=pivot.index,
                    y=pivot[label],
                    name=label.capitalize(),
                    fill="tonexty",
                    line_color=colors.get(label, "#999"),
                )
            )
    fig.update_layout(title="Comment Sentiment Over Time", hovermode="x unified")
    return fig


def question_words_bar(comments_df: pd.DataFrame) -> go.Figure:
    """Bar chart: comments starting with question words."""
    if comments_df.empty:
        return go.Figure()

    question_words = ["what", "how", "why", "where", "who", "which", "when", "is", "are", "do", "does", "can"]
    word_counts = {}
    for text in comments_df["comment_text"].dropna():
        first_word = str(text).strip().lower().split()[0] if str(text).strip() else ""
        if first_word in question_words:
            word_counts[first_word] = word_counts.get(first_word, 0) + 1

    if not word_counts:
        return go.Figure().update_layout(title="No question comments found")

    sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
    words, counts = zip(*sorted_words)

    fig = px.bar(
        x=list(counts),
        y=list(words),
        orientation="h",
        labels={"x": "Number of Comments", "y": "Starts With"},
        title="Questions Your Audience Asks",
        color_discrete_sequence=[PRIMARY],
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return fig


def comment_length_histogram(comments_df: pd.DataFrame) -> go.Figure:
    """Histogram of comment character lengths."""
    if comments_df.empty:
        return go.Figure()

    lengths = comments_df["comment_text"].dropna().str.len()
    fig = px.histogram(
        x=lengths,
        nbins=30,
        labels={"x": "Comment Length (characters)"},
        title="Comment Length Distribution",
        color_discrete_sequence=[PRIMARY],
    )
    return fig


def top_commented_posts_bar(df: pd.DataFrame, comments_df: pd.DataFrame, n: int = 10) -> go.Figure:
    """Bar chart: posts with most comments, with sentiment breakdown."""
    if comments_df.empty or "sentiment_label" not in comments_df.columns:
        return go.Figure()

    top_ids = df.nlargest(n, "comments_count")["post_id"].tolist()
    filtered = comments_df[comments_df["post_id"].isin(top_ids)]

    pivot = (
        filtered.groupby(["post_id", "sentiment_label"])
        .size()
        .reset_index(name="count")
    )
    # Add caption labels
    id_to_caption = dict(zip(df["post_id"], df["caption"].str[:40] + "…"))
    pivot["label"] = pivot["post_id"].map(id_to_caption)

    colors = {"positive": "#4caf50", "neutral": "#ffeb3b", "negative": SECONDARY}

    fig = px.bar(
        pivot,
        x="count",
        y="label",
        color="sentiment_label",
        orientation="h",
        labels={"count": "Comments", "label": "", "sentiment_label": "Sentiment"},
        title=f"Top {n} Most-Commented Posts (by sentiment)",
        color_discrete_map=colors,
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return fig
