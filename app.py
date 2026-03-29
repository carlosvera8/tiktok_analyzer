"""
app.py — TikTok Content Analyzer
Home page: data upload, API key config, session state initialization.
All other pages read from st.session_state populated here.
"""

import os
import streamlit as st
from dotenv import load_dotenv

from src.data_loader import load_posts, load_comments

load_dotenv()

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="TikTok Content Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session state defaults ─────────────────────────────────────────────────────
if "posts_df" not in st.session_state:
    st.session_state.posts_df = None
if "comments_df" not in st.session_state:
    st.session_state.comments_df = None
if "hashtags_df" not in st.session_state:
    st.session_state.hashtags_df = None
if "api_key" not in st.session_state:
    st.session_state.api_key = os.getenv("ANTHROPIC_API_KEY", "")
if "ocr_cache" not in st.session_state:
    st.session_state.ocr_cache = {}
if "claude_results" not in st.session_state:
    st.session_state.claude_results = {}

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("TikTok Analyzer")
    st.divider()

    # API key input
    api_key_input = st.text_input(
        "Anthropic API Key",
        value=st.session_state.api_key,
        type="password",
        help="Required for AI Recommendations (page 6). Get one at console.anthropic.com",
        placeholder="sk-ant-...",
    )
    if api_key_input != st.session_state.api_key:
        st.session_state.api_key = api_key_input
        st.session_state.claude_results = {}  # invalidate cached AI responses

    if st.session_state.api_key:
        st.success("API key set", icon="🔓")
    else:
        st.info("No API key — AI features locked", icon="🔒")

    st.divider()

    if st.session_state.posts_df is not None:
        df = st.session_state.posts_df
        st.metric("Posts loaded", len(df))
        st.metric(
            "Date range",
            f"{df['post_date'].min().strftime('%b %d, %Y')} –\n{df['post_date'].max().strftime('%b %d, %Y')}",
        )
        if st.session_state.comments_df is not None:
            st.metric("Comments loaded", len(st.session_state.comments_df))

# ── Main content ───────────────────────────────────────────────────────────────
st.title("TikTok Content Analyzer")
st.markdown(
    "Upload your post data to unlock insights about your audience, "
    "content performance, and AI-powered content recommendations."
)

# ── How to get your data expander ─────────────────────────────────────────────
with st.expander("How to get your TikTok data (start here if you're new)", expanded=False):
    st.markdown("""
### Step-by-step: Exporting your TikTok post data

TikTok doesn't provide a bulk analytics export for free accounts, so the easiest approach
is to manually fill in the CSV template using TikTok's built-in analytics.

**1. Switch to a Creator or Business account (free)**
- Profile → ⋮ (three dots) → Settings → Manage Account → Switch to Business Account

**2. Open Analytics**
- Profile → ⋮ → Creator Tools → Analytics → Content tab

**3. For each post, record:**
- Date posted and time
- Caption / description
- Hashtags used
- Likes, Comments, Shares, Saves, Views

**4. For comments**, open each post and copy the comment text into the comments CSV.

**5. Fill in the template CSVs** (download below) and upload them here.

> **Tip:** Start with your last 30–60 posts. 200+ posts gives the best patterns,
> but you'll see meaningful insights with as few as 20.
""")

st.divider()

# ── Download templates ─────────────────────────────────────────────────────────
st.subheader("Download templates")
col1, col2 = st.columns(2)

with col1:
    try:
        with open("data/templates/posts_template.csv", "rb") as f:
            st.download_button(
                "Download Posts Template",
                data=f,
                file_name="posts_template.csv",
                mime="text/csv",
                use_container_width=True,
            )
    except FileNotFoundError:
        st.warning("Template file not found.")

with col2:
    try:
        with open("data/templates/comments_template.csv", "rb") as f:
            st.download_button(
                "Download Comments Template",
                data=f,
                file_name="comments_template.csv",
                mime="text/csv",
                use_container_width=True,
            )
    except FileNotFoundError:
        st.warning("Template file not found.")

st.divider()

# ── Upload section ─────────────────────────────────────────────────────────────
st.subheader("Upload your data")

col_posts, col_comments = st.columns(2)

with col_posts:
    posts_file = st.file_uploader(
        "Posts CSV (required)",
        type=["csv"],
        help="Upload your filled-in posts_template.csv",
    )

with col_comments:
    comments_file = st.file_uploader(
        "Comments CSV (optional)",
        type=["csv"],
        help="Upload your filled-in comments_template.csv — unlocks Audience Insights",
    )

# Process uploads
if posts_file is not None:
    df_posts, errors = load_posts(posts_file)
    if errors:
        for e in errors:
            st.error(f"Posts file error: {e}")
    else:
        from src.data_loader import parse_hashtags
        st.session_state.posts_df = df_posts
        st.session_state.hashtags_df = parse_hashtags(df_posts)
        st.session_state.claude_results = {}  # invalidate AI cache on new data

if comments_file is not None:
    df_comments, errors = load_comments(comments_file)
    if errors:
        for e in errors:
            st.error(f"Comments file error: {e}")
    else:
        st.session_state.comments_df = df_comments

# ── Sample data ────────────────────────────────────────────────────────────────
st.divider()
st.subheader("No data yet? Try the sample")
st.markdown(
    "Load 10 sample posts (food opinion TikToks) to explore all dashboard features "
    "before entering your own data."
)

if st.button("Load Sample Data", use_container_width=False, type="secondary"):
    import io
    from src.data_loader import parse_hashtags

    try:
        with open("data/sample/sample_posts.csv", "rb") as f:
            df_posts, errors = load_posts(io.BytesIO(f.read()))
        if errors:
            st.error(f"Sample data error: {errors}")
        else:
            st.session_state.posts_df = df_posts
            st.session_state.hashtags_df = parse_hashtags(df_posts)

        with open("data/sample/sample_comments.csv", "rb") as f:
            df_comments, errors = load_comments(io.BytesIO(f.read()))
        if not errors:
            st.session_state.comments_df = df_comments

        st.session_state.claude_results = {}
        st.success("Sample data loaded! Navigate to any page using the sidebar.")
        st.rerun()
    except FileNotFoundError:
        st.error("Sample data files not found.")

# ── Status banner ──────────────────────────────────────────────────────────────
if st.session_state.posts_df is not None:
    df = st.session_state.posts_df
    has_comments = st.session_state.comments_df is not None
    has_key = bool(st.session_state.api_key)

    st.divider()
    st.success(
        f"**{len(df)} posts loaded** | "
        f"{df['post_date'].min().strftime('%b %d, %Y')} – {df['post_date'].max().strftime('%b %d, %Y')} | "
        f"Comments: {'yes' if has_comments else 'no'} | "
        f"API key: {'set' if has_key else 'not set'}"
    )
    st.info("Use the sidebar to navigate to any analysis page.")
