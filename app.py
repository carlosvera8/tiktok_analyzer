"""
app.py — TikTok Content Analyzer
Home page: data upload, API key config, session state initialization.
All other pages read from st.session_state populated here.
"""

import io
import os

import streamlit as st
from dotenv import load_dotenv

from src.data_loader import load_tiktok_export, _load_posts_csv, _load_comments_csv, parse_hashtags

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

    api_key_input = st.text_input(
        "Anthropic API Key",
        value=st.session_state.api_key,
        type="password",
        help="Required for AI Recommendations (page 6). Get one at console.anthropic.com",
        placeholder="sk-ant-...",
    )
    if api_key_input != st.session_state.api_key:
        st.session_state.api_key = api_key_input
        st.session_state.claude_results = {}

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

# ── Main content ───────────────────────────────────────────────────────────────
st.title("TikTok Content Analyzer")
st.markdown(
    "Upload your TikTok data export to unlock insights about your content performance "
    "and AI-powered recommendations."
)

# ── How to export expander ─────────────────────────────────────────────────────
with st.expander("How to export your TikTok data", expanded=False):
    st.markdown("""
1. Open TikTok → **Profile** → tap **⋮** (top right) → **Settings and privacy**
2. Scroll to **Account** → **Download your data**
3. Select **JSON** format (not TXT)
4. Tap **Request data** — TikTok will email you when the file is ready (usually within 24 hours)
5. Download the ZIP, extract it, and upload **`user_data_tiktok.json`** below

> **Note:** The export includes likes and saves per post, but not views, comments received,
> or shares — those metrics won't be available in the dashboard.
""")

st.divider()

# ── File upload ────────────────────────────────────────────────────────────────
st.subheader("Upload your data export")

export_file = st.file_uploader(
    "user_data_tiktok.json",
    type=["json"],
    help="The JSON file from TikTok's 'Download your data' export",
)

if export_file is not None:
    with st.spinner("Loading posts…"):
        df_posts, errors = load_tiktok_export(export_file)

    if errors:
        for e in errors:
            st.error(e)
    else:
        st.session_state.posts_df = df_posts
        st.session_state.hashtags_df = parse_hashtags(df_posts)
        st.session_state.comments_df = None
        st.session_state.claude_results = {}
        st.rerun()

# ── Sample data ────────────────────────────────────────────────────────────────
st.divider()
st.subheader("No file yet? Try the sample")
st.markdown("Load 10 sample posts to explore all dashboard features before uploading your own data.")

if st.button("Load Sample Data", use_container_width=False, type="secondary"):
    try:
        with open("data/sample/sample_posts.csv", "rb") as f:
            df_posts, errors = _load_posts_csv(io.BytesIO(f.read()))
        if errors:
            st.error(f"Sample data error: {errors}")
        else:
            st.session_state.posts_df = df_posts
            st.session_state.hashtags_df = parse_hashtags(df_posts)

        with open("data/sample/sample_comments.csv", "rb") as f:
            df_comments, errors = _load_comments_csv(io.BytesIO(f.read()))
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
