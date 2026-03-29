"""
5_OCR_Extractor.py — Upload post images, extract on-image text via EasyOCR.
Results are exported as a CSV the user can paste back into their posts CSV.
"""

import io
import streamlit as st
import pandas as pd
from PIL import Image

from src.ocr import extract_text_from_bytes, get_ocr_reader

st.set_page_config(page_title="OCR Extractor", page_icon="🔍", layout="wide")

# ── Guard ──────────────────────────────────────────────────────────────────────
if "posts_df" not in st.session_state or st.session_state.posts_df is None:
    st.warning("Please upload your data on the Home page first.")
    st.stop()

df = st.session_state.posts_df

st.title("OCR Text Extractor")
st.markdown(
    "Upload your post images to automatically extract the on-image text. "
    "The extracted text is used by the AI to better understand your content themes."
)

# ── Load OCR reader (cached) ───────────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading OCR model (first run only)...")
def load_reader():
    return get_ocr_reader()

reader = load_reader()

if reader is None:
    st.error(
        "EasyOCR could not be loaded. "
        "Make sure it's installed: `pip install easyocr`\n\n"
        "On Windows, EasyOCR requires PyTorch. "
        "If the install fails, try: `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu` "
        "then `pip install easyocr`"
    )
    st.stop()

# ── Image uploader ─────────────────────────────────────────────────────────────
st.subheader("Upload Post Images")
uploaded_files = st.file_uploader(
    "Select one or more post images",
    type=["png", "jpg", "jpeg", "webp"],
    accept_multiple_files=True,
    help="Upload the actual images you posted on TikTok",
)

if not uploaded_files:
    st.info(
        "Upload your post images above. "
        "Each image will be mapped to a post ID from your data."
    )
    st.stop()

st.divider()

# ── Map images to post IDs ─────────────────────────────────────────────────────
st.subheader("Map Images to Post IDs")
st.caption(
    "Select which post each image belongs to. "
    "The extracted text will be stored under that post ID."
)

post_id_options = ["-- select --"] + df["post_id"].tolist()

# Build a preview table of captions to help identify posts
with st.expander("Post ID reference (click to expand)"):
    ref_df = df[["post_id", "post_date", "caption"]].copy()
    ref_df["post_date"] = ref_df["post_date"].dt.strftime("%Y-%m-%d")
    st.dataframe(ref_df, use_container_width=True, hide_index=True)

mappings = {}  # filename → post_id
for uploaded_file in uploaded_files:
    col_img, col_select = st.columns([1, 2])
    with col_img:
        st.image(uploaded_file, width=200, caption=uploaded_file.name)
    with col_select:
        selected_id = st.selectbox(
            f"Post ID for {uploaded_file.name}",
            options=post_id_options,
            key=f"pid_{uploaded_file.name}",
        )
        if selected_id != "-- select --":
            mappings[uploaded_file.name] = selected_id

st.divider()

# ── Run OCR ────────────────────────────────────────────────────────────────────
if mappings:
    st.subheader(f"Extract Text ({len(mappings)} image{'s' if len(mappings) > 1 else ''} mapped)")

    if st.button("Run OCR", type="primary", use_container_width=False):
        ocr_cache = st.session_state.get("ocr_cache", {})
        progress = st.progress(0)
        results = []

        files_by_name = {f.name: f for f in uploaded_files}
        to_process = {
            name: pid for name, pid in mappings.items()
            if pid not in ocr_cache
        }
        already_cached = {
            name: pid for name, pid in mappings.items()
            if pid in ocr_cache
        }

        if already_cached:
            st.info(f"{len(already_cached)} image(s) already extracted (cached). Hit Regenerate below to redo.")

        for i, (filename, post_id) in enumerate(to_process.items()):
            f = files_by_name[filename]
            f.seek(0)
            image_bytes = f.read()

            with st.spinner(f"Extracting: {filename}..."):
                text, error = extract_text_from_bytes(image_bytes, reader=reader)

            if error:
                st.warning(f"Could not extract text from {filename}: {error}")
                text = ""

            ocr_cache[post_id] = text
            progress.progress((i + 1) / len(to_process))

        st.session_state.ocr_cache = ocr_cache
        st.success(f"OCR complete for {len(to_process)} image(s).")

# ── Review and edit results ────────────────────────────────────────────────────
ocr_cache = st.session_state.get("ocr_cache", {})
relevant_cache = {pid: ocr_cache[pid] for pid in mappings.values() if pid in ocr_cache}

if relevant_cache:
    st.divider()
    st.subheader("Review Extracted Text")
    st.caption("Edit any errors in the text areas below before exporting.")

    edited = {}
    for post_id, text in relevant_cache.items():
        caption_preview = ""
        row = df[df["post_id"] == post_id]
        if not row.empty:
            caption_preview = row.iloc[0]["caption"][:60]

        col_id, col_text = st.columns([1, 3])
        with col_id:
            st.markdown(f"**{post_id}**")
            if caption_preview:
                st.caption(caption_preview + "…")
        with col_text:
            edited_text = st.text_area(
                f"Extracted text for {post_id}",
                value=text,
                height=80,
                key=f"edit_{post_id}",
                label_visibility="collapsed",
            )
            edited[post_id] = edited_text

    # Update cache with edits
    st.session_state.ocr_cache.update(edited)

    st.divider()

    # ── Export ─────────────────────────────────────────────────────────────────
    st.subheader("Export OCR Results")
    st.markdown(
        "Download this CSV and **paste the `ocr_text` values** into your posts CSV, "
        "then re-upload on the Home page."
    )

    export_df = pd.DataFrame(
        [{"post_id": pid, "ocr_text": text} for pid, text in edited.items()]
    )
    csv_bytes = export_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download OCR Results CSV",
        data=csv_bytes,
        file_name="ocr_results.csv",
        mime="text/csv",
        type="primary",
    )

    with st.expander("Preview export data"):
        st.dataframe(export_df, use_container_width=True, hide_index=True)
