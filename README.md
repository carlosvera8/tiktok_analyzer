# TikTok Content Analyzer

A Streamlit dashboard that analyzes your TikTok post performance, uncovers audience patterns, and uses Claude AI to generate actionable content recommendations and post ideas.

Built for creators who post static image content (opinion questions, debate posts, etc.).

---

## Features

| Page | What it shows |
|---|---|
| **Overview** | KPI cards, engagement trend, interaction breakdown, views vs ER scatter |
| **Content Performance** | Sortable post table, top/bottom posts, hashtag analysis, word clouds |
| **Audience Insights** | Comment sentiment, question analysis, recurring themes, word cloud |
| **Posting Strategy** | Day×hour heatmap, optimal posting windows, frequency trends |
| **OCR Extractor** | Upload post images → auto-extract on-image text |
| **AI Recommendations** | Claude-powered strategy analysis, 10 post ideas, comment insights |

Pages 1–5 work without an API key. Page 6 requires an Anthropic API key.

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

**Post-install** (required for sentiment analysis):
```bash
python -m textblob.download_corpora
```

**Windows note for EasyOCR**: If EasyOCR fails to install, install PyTorch first:
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install easyocr
```

### 2. Set your API key (optional, for AI features)

Copy `.env.example` to `.env` and add your key:
```
ANTHROPIC_API_KEY=sk-ant-...
```
Or paste it directly in the app's sidebar.

### 3. Run the app

```bash
streamlit run app.py
```

---

## Getting your TikTok data

### Step 1 — Switch to a Creator account
Profile → ⋮ → Settings → Manage Account → Switch to Business/Creator Account (free)

### Step 2 — Find your analytics
Profile → ⋮ → Creator Tools → Analytics → **Content tab**

### Step 3 — Fill in the posts CSV
Download `data/templates/posts_template.csv` and fill it in:

| Column | Where to find it |
|---|---|
| `post_date` | When you posted |
| `post_time` | HH:MM format (24h) |
| `caption` | Your post description |
| `hashtags` | Space-separated: `#food #chile` |
| `likes` | Analytics → Content → per post |
| `comments_count` | Same |
| `shares` | Same |
| `saves` | Same |
| `views` | Same (enables engagement rate %) |
| `category` | Your own label: Food, Culture, etc. |

### Step 4 — Fill in the comments CSV
Open each post, copy comment text into `data/templates/comments_template.csv`.
Comments are optional but unlock the Audience Insights page.

### Step 5 — Upload on the Home page
Upload both files. Or click **Load Sample Data** to explore with example data first.

---

## CSV column reference

### posts_template.csv

| Column | Required | Format |
|---|---|---|
| `post_id` | Yes | Any unique string (e.g., POST_001) |
| `post_date` | Yes | YYYY-MM-DD |
| `post_time` | No | HH:MM (24h) |
| `caption` | Yes | Text |
| `hashtags` | No | `#tag1 #tag2` |
| `likes` | Yes | Integer |
| `comments_count` | Yes | Integer |
| `shares` | Yes | Integer |
| `saves` | Yes | Integer |
| `views` | No | Integer (enables ER%) |
| `ocr_text` | No | From OCR Extractor page |
| `category` | No | Your label |

### comments_template.csv

| Column | Required | Format |
|---|---|---|
| `post_id` | Yes | Must match a post_id |
| `comment_id` | No | Any unique string |
| `comment_text` | Yes | Text |
| `likes_on_comment` | No | Integer |
| `is_reply` | No | TRUE/FALSE |

---

## Engagement metrics

```
engagement_rate        = (likes + comments + shares + saves) / views × 100
comment_quality_ratio  = comments / (likes + 1) × 100
```

`engagement_rate` requires view data. Without it, the app shows `total_interactions` instead.

---

## Project structure

```
tiktok_analyzer/
├── app.py                      # Home page — data upload + session state
├── pages/
│   ├── 1_Overview.py
│   ├── 2_Content_Performance.py
│   ├── 3_Audience_Insights.py
│   ├── 4_Posting_Strategy.py
│   ├── 5_OCR_Extractor.py
│   └── 6_AI_Recommendations.py
├── src/
│   ├── data_loader.py          # CSV validation and processing
│   ├── metrics.py              # Aggregate metric helpers
│   ├── sentiment.py            # TextBlob comment sentiment
│   ├── ocr.py                  # EasyOCR image text extraction
│   ├── claude_client.py        # Claude API prompt builders
│   └── charts.py               # Plotly chart factory
├── data/
│   ├── templates/              # CSV templates to download
│   └── sample/                 # Sample data for demo
├── requirements.txt
└── .env.example
```
