# TikTok Content Analyzer

A Streamlit dashboard that analyzes your TikTok post performance using your official TikTok data export. Uncovers content patterns, posting habits, audio trends, and uses Claude AI to generate actionable strategy recommendations.

Built for creators who post static image content (opinion questions, debate posts, etc.).

---

## Features

| Page | What it shows |
|---|---|
| **Overview** | KPI cards (total likes, saves, avg save rate), interactions over time, likes vs saves breakdown |
| **Content Resonance** | Likes vs saves scatter, top/bottom posts, save rate histogram, hashtag performance |
| **Topic Analysis** | Question vs statement framing, high-save vs low-save word comparison, bigrams, caption length scatter, word cloud |
| **Posting Strategy** | Day×hour heatmap, optimal posting windows, frequency vs interactions trends |
| **Audio Trends** | Original vs licensed audio comparison, top sounds by avg interactions, usage over time |
| **AI Recommendations** | Claude-powered strategy analysis, post idea generator, caption pattern analysis |

Pages 1–5 work without an API key. Page 6 requires an Anthropic API key.

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your API key (optional, for AI features)

Paste your Anthropic API key in the app's sidebar on the Home page, or set it in a `.env` file:
```
ANTHROPIC_API_KEY=sk-ant-...
```

### 3. Run the app

```bash
streamlit run app.py
```

---

## Getting your TikTok data

TikTok lets you export your full account data as a JSON file. This is the only file the app needs.

### Step 1 — Request your data export

1. Open TikTok → Profile → ☰ → **Settings and privacy**
2. Go to **Account** → **Download your data**
3. Select **JSON** format and request the download
4. Wait for the email (usually a few hours to a day)

### Step 2 — Find the right file

After downloading and unzipping, locate:
```
TikTok_Data_XXXXXXXXXX/user_data_tiktok.json
```

### Step 3 — Upload on the Home page

Click **Browse files** and upload `user_data_tiktok.json`. All pages populate automatically.

> You can also click **Load Sample Data** to explore the app without uploading your own file.

---

## What data is used

The app reads from the `Post > Posts > VideoList` section of your export. Each post provides:

| Field in export | Used as |
|---|---|
| `Date` | Post timestamp (date, hour, day of week, month) |
| `Title` | Caption text + hashtag extraction |
| `Likes` | Likes count |
| `NumberOfCollections` | Saves count |
| `Sound` | Audio track name |
| `Location` | Location tag (stored but not visualized) |

**Not available in the export:** views, shares, received comments, follower demographics.

---

## Engagement metrics

Since views are not included in the export, the app uses:

```
total_interactions = likes + saves
save_rate          = saves / (likes + 1) × 100
```

`save_rate` measures how often viewers bookmark a post relative to likes — a strong signal of reference-worthy content.

---

## Project structure

```
tiktok_analyzer/
├── app.py                      # Home page — data upload + session state
├── pages/
│   ├── 1_Overview.py
│   ├── 2_Content_Resonance.py
│   ├── 3_Topic_Analysis.py
│   ├── 4_Posting_Strategy.py
│   ├── 5_Audio_Trends.py
│   └── 6_AI_Recommendations.py
├── src/
│   ├── data_loader.py          # JSON ingestion and metric computation
│   ├── metrics.py              # Aggregate metric helpers
│   ├── claude_client.py        # Claude API prompt builders
│   └── charts.py               # Plotly chart factory
├── requirements.txt
└── .env.example
```
