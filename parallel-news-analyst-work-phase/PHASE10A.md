# Phase 10 (Part A) — Dashboard (Plotly + Streamlit)

**Project:** Parallel Multi-Agent News Analyst
**Status:** ✅ DONE (Part A of 3 — Part B: MLflow and Part C: Docker still pending)

---

## 1. Summary of What We Did

Built the **Dashboard** (`dashboard/app.py`) — a Streamlit web app that connects to the FastAPI WebSocket endpoint (`/ws/analyze`, built in Phase 9), triggers the full pipeline live, streams progress updates to the user in real time, and renders the final `FinalReport` results as interactive Plotly charts and expandable article cards.

**Approach decision:** Chose **Streamlit** (over raw Plotly + HTML/JS) because it lets the WebSocket client call, data handling, and chart rendering all live in one Python file with minimal code — Plotly charts embed directly via `st.plotly_chart()`, with no separate HTML/JS/CSS needed.

Dashboard features:
- **Run Analysis** button — triggers a fresh WebSocket connection to the pipeline and shows live progress messages as each stage completes (mirroring the same 7 stages from Phase 9's `test_websocket.py`: `started` → `scraping` → `scraping_done` → `analyzing` → `analyzing_done` → `merging` → `complete`).
- **Overview metrics** — Total Articles, Avg Credibility Score, Avg Sentiment Score.
- **Sentiment Distribution** — donut/pie chart.
- **Bias Distribution** — bar chart, colored by bias label.
- **Credibility Score by Article** — bar chart with a red-to-green color scale (0 to 1), x-axis labeled by article title.
- **Article Details** — one expandable card per article, showing sentiment, bias, credibility score, full summary text, key points, and a link to the original article.

### Concept — Simple Analogy

The Dashboard is like a **newsroom TV wall**. Up until this phase, all the pipeline's output was raw JSON printed to a terminal — accurate, but hard to read at a glance. The Dashboard turns that same data into visual charts: how many articles are positive vs. negative (pie chart), how the bias labels are distributed (bar chart), how credible each story is (color-coded bar chart), and a browsable set of cards with the full detail for every story — the same way a newsroom's TV wall gives an at-a-glance view of everything happening across the desks.

---

## 2. Full Command Sequence (in exact order run)

```cmd
pip show streamlit plotly
pip install streamlit plotly --prefer-binary
```

```cmd
type nul > dashboard\__init__.py
type nul > dashboard\app.py
notepad dashboard\app.py
```
→ Ctrl+A → Delete → paste full dashboard code → Ctrl+S → close Notepad

```cmd
python -m py_compile dashboard\app.py
```

**Terminal 1 (FastAPI backend, from Phase 9):**
```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```

**Terminal 2 (Streamlit dashboard):**
```cmd
cd D:\project\parallel-news-analyst
venv\Scripts\activate
streamlit run dashboard\app.py
```

→ First "Run Analysis" click failed with `[WinError 10061] No connection could be made because the target machine actively refused it` (Terminal 1's server wasn't actually running at that point — see Section 4).

Restarted the FastAPI server (Terminal 1):
```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```
→ This crashed on startup with `TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'` (a FastAPI/Starlette version mismatch caused by installing Streamlit — see Section 4).

Diagnosed versions:
```cmd
pip show fastapi starlette uvicorn streamlit
```

Fixed by upgrading FastAPI:
```cmd
pip install --upgrade fastapi
pip show fastapi
```

Restarted the FastAPI server again (Terminal 1):
```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```
→ Started cleanly this time.

Back in the browser, clicked **"Run Analysis"** again on the Streamlit dashboard (Terminal 2 already running) → full pipeline completed and rendered successfully (see Section 3).

---

## 3. Full Step-by-Step Walkthrough with Actual Output

### Step 1 — Installed Streamlit and Plotly

```cmd
pip show streamlit plotly
pip install streamlit plotly --prefer-binary
```

### Step 2 — Created dashboard files

```cmd
type nul > dashboard\__init__.py
type nul > dashboard\app.py
```

### Step 3 — Opened in Notepad, pasted full content, saved

```cmd
notepad dashboard\app.py
```

Standard workflow: Ctrl+A → Delete → pasted full code (see Section 5) → Ctrl+S → closed Notepad.

### Step 4 — Syntax check

```cmd
python -m py_compile dashboard\app.py
```

No output — no syntax errors.

### Step 5 — First dashboard launch attempt (connection refused)

Started Streamlit in a second terminal:
```cmd
cd D:\project\parallel-news-analyst
venv\Scripts\activate
streamlit run dashboard\app.py
```

The dashboard UI loaded correctly in the browser (title, caption, "Run Analysis" button all rendered). Clicking **"Run Analysis"** produced:

```
Pipeline error: [WinError 10061] No connection could be made because the target machine actively refused it
```

**Cause:** the FastAPI server (from Phase 9) was not actually running in its terminal at that moment — the WebSocket client had nothing to connect to on port 8000.

### Step 6 — Restarted FastAPI server (hit a version-mismatch crash)

```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```

**Actual terminal output (crash on startup):**

```
File "D:\project\parallel-news-analyst\api\main.py", line 21, in <module>
    app = FastAPI(title="Parallel Multi-Agent News Analyst API")
          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
File "D:\project\parallel-news-analyst\venv\Lib\site-packages\fastapi\applications.py", line 896, in __init__
  ] = webhooks or routing.APIRouter()
      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
File "D:\project\parallel-news-analyst\venv\Lib\site-packages\fastapi\routing.py", line 837, in __init__
  super().__init__(
TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'
```

### Step 7 — Diagnosed the version mismatch

```cmd
pip show fastapi starlette uvicorn streamlit
```

**Versions found:**

| Package | Version |
|---|---|
| fastapi | 0.115.4 |
| starlette | 1.3.1 |
| uvicorn | 0.32.0 |
| streamlit | 1.61.1 |

**Root cause:** installing `streamlit` pulled in a newer `starlette` (`1.3.1`) as a shared dependency (both `fastapi` and `streamlit` require `starlette`). This newer Starlette version had already **removed** the `on_startup` keyword argument from its internal `Router.__init__()` — but the older, previously-pinned `fastapi 0.115.4` was still written to pass that now-removed argument internally, causing the crash the moment `FastAPI(...)` was instantiated.

### Step 8 — Fixed by upgrading FastAPI

```cmd
pip install --upgrade fastapi
pip show fastapi
```

FastAPI upgraded from `0.115.4` to `0.141.1` — a version compatible with the newer Starlette API.

### Step 9 — Restarted the server (success)

```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```

**Actual terminal output (clean start):**

```
(venv) D:\project\parallel-news-analyst>uvicorn api.main:app --reload --reload-dir api --port 8000
INFO:     Will watch for changes in these directories: ['D:\\project\\parallel-news-analyst\\api']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [17336] using WatchFiles
2026-08-08 22:50:34,850 - INFO - Loading faiss with AVX2 support.
2026-08-08 22:50:34,874 - INFO - Successfully loaded faiss with AVX2 support.
INFO:     Started server process [3792]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### Step 10 — Re-ran the dashboard (full success)

With the FastAPI server now running cleanly in Terminal 1, went back to the Streamlit dashboard (already running in Terminal 2, browser tab at `http://localhost:8501`) and clicked **"Run Analysis"** again.

**Confirmed working (from screenshots):**
- Root endpoint check (`http://127.0.0.1:8000`) returned `{"status":"ok","message":"News Analyst API is running. Connect to /ws/analyze for live analysis."}`, confirming the backend was reachable.
- Dashboard "Overview" section rendered: **Total Articles: 5**, **Avg Credibility Score: 0.00**, **Avg Sentiment Score: 0.95**.
- **Sentiment Distribution** donut chart rendered: 60% positive, 40% negative.
- **Bias Distribution** bar chart rendered: 4 articles labeled "center", 1 labeled "left".
- **Credibility Score by Article** bar chart rendered: all 5 articles at credibility 0 (correctly, since this batch's 5 scraped articles were all on unrelated topics — Todd Blanche/AG confirmation, Colombia aid, Messi's father, Spain-Italy border row, Madonna tribute — so no cross-source corroboration existed within the batch, consistent with the FactCheck Agent's design from Phase 7/8), with the color scale legend correctly showing red (0) to green (1).
- **Article Details** expandable cards rendered correctly — first card expanded showed: Sentiment: negative (0.98), Bias: center (0.60), Credibility: 0.00 (0 corroborating sources), and the full summary text for the "Todd Blanche" article.

The Avg Credibility Score of 0.00 and all-zero credibility bars are **expected, not a bug** — they correctly reflect the FactCheck Agent's cross-source corroboration logic (Phase 7) given this particular batch had no topic overlap between its 5 scraped articles.

---

## 4. Errors Faced & How We Solved Them

**Error 1: `[WinError 10061] No connection could be made because the target machine actively refused it`**

- **Symptom:** clicking "Run Analysis" on the dashboard immediately failed with a Windows socket-refused error instead of showing any progress messages.
- **Root cause:** the FastAPI backend server (from Phase 9) was not actually running on port 8000 at the time — its terminal window had been closed or the process had stopped, so there was nothing listening for the WebSocket client to connect to.
- **Fix:** restarted the FastAPI server in its own terminal (`uvicorn api.main:app --reload --reload-dir api --port 8000`) and kept it running throughout dashboard testing.
- **Lesson recorded:** running the dashboard **always requires two terminals open simultaneously** — one for the FastAPI backend, one for Streamlit. If the dashboard ever shows this exact error again, check the backend terminal first before assuming a code bug.

**Error 2: `TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'` — FastAPI/Starlette version mismatch**

- **Symptom:** restarting the FastAPI server (after fixing Error 1) crashed immediately on startup at `app = FastAPI(title=...)` in `api/main.py`, with a `TypeError` originating deep inside FastAPI's internal `routing.py` / Starlette's `Router.__init__()`.
- **Root cause:** installing `streamlit` (Step 1) pulled in a newer version of `starlette` (`1.3.1`) as a shared dependency, since both `fastapi` and `streamlit` depend on it. This newer Starlette had removed the `on_startup` parameter that the older, already-installed `fastapi` (`0.115.4`) still relied on internally — a classic transitive-dependency version conflict introduced by installing an unrelated package (Streamlit) that happened to share a dependency (Starlette) with an existing package (FastAPI).
- **Fix:**
  1. Confirmed exact installed versions with `pip show fastapi starlette uvicorn streamlit`.
  2. Upgraded FastAPI to the latest compatible version: `pip install --upgrade fastapi` (went from `0.115.4` → `0.141.1`).
  3. Restarted the server — started cleanly.
- **Lesson recorded for future phases:** installing a new package (especially a large one like Streamlit, which has many of its own dependencies) can silently upgrade shared dependencies of already-installed packages and break them. **After installing any new major package going forward, re-verify that the FastAPI server still starts cleanly before assuming everything else in the project is unaffected.**

---

## 5. Final Working Code

### `dashboard/__init__.py`
Empty file (no content needed).

### `dashboard/app.py`

```python
import sys
import os
import json
import asyncio

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import pandas as pd
import plotly.express as px
import websocket

st.set_page_config(page_title="Parallel News Analyst Dashboard", layout="wide")

WS_URL = "ws://127.0.0.1:8000/ws/analyze"


def run_pipeline_sync(progress_placeholder) -> list:
    """
    Connects to the FastAPI WebSocket endpoint, updates a Streamlit
    placeholder live as progress messages arrive, and returns the final
    list of report dicts once the 'complete' stage is received.

    Uses the synchronous websocket-client library (already used in Phase 9's
    test_websocket.py) rather than an async client, since Streamlit's
    execution model is simpler to reason about with a blocking call here.
    """
    reports = []
    result_holder = {"reports": None, "error": None}

    def on_message(ws, message):
        data = json.loads(message)
        stage = data.get("stage")
        msg = data.get("message")
        progress_placeholder.info(f"**[{stage}]** {msg}")

        if stage == "complete":
            result_holder["reports"] = data.get("reports", [])
            ws.close()
        elif stage == "error":
            result_holder["error"] = msg
            ws.close()

    def on_error(ws, error):
        result_holder["error"] = str(error)

    ws = websocket.WebSocketApp(WS_URL, on_message=on_message, on_error=on_error)
    ws.run_forever()

    if result_holder["error"]:
        st.error(f"Pipeline error: {result_holder['error']}")
        return []

    return result_holder["reports"] or []


def build_dataframe(reports: list) -> pd.DataFrame:
    """Flattens the nested FinalReport JSON structure into a flat DataFrame for charting."""
    rows = []
    for r in reports:
        sentiment = r.get("sentiment") or {}
        bias = r.get("bias") or {}
        summary = r.get("summary") or {}
        fact_check = r.get("fact_check") or {}

        rows.append({
            "title": r.get("title", "Untitled"),
            "article_url": r.get("article_url", ""),
            "sentiment_label": sentiment.get("sentiment_label", "unknown"),
            "sentiment_score": sentiment.get("sentiment_score", 0.0),
            "bias_label": bias.get("bias_label", "unknown"),
            "bias_score": bias.get("bias_score", 0.0),
            "summary_text": summary.get("summary", ""),
            "key_points": summary.get("key_points", []),
            "credibility_score": fact_check.get("credibility_score", 0.0),
            "similar_articles_found": fact_check.get("similar_articles_found", 0),
        })
    return pd.DataFrame(rows)


def render_dashboard(df: pd.DataFrame):
    st.subheader("Overview")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Articles", len(df))
    col2.metric("Avg Credibility Score", f"{df['credibility_score'].mean():.2f}" if len(df) else "N/A")
    col3.metric("Avg Sentiment Score", f"{df['sentiment_score'].mean():.2f}" if len(df) else "N/A")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("**Sentiment Distribution**")
        sentiment_counts = df["sentiment_label"].value_counts().reset_index()
        sentiment_counts.columns = ["sentiment_label", "count"]
        fig_sentiment = px.pie(sentiment_counts, names="sentiment_label", values="count", hole=0.4)
        st.plotly_chart(fig_sentiment, use_container_width=True)

    with chart_col2:
        st.markdown("**Bias Distribution**")
        bias_counts = df["bias_label"].value_counts().reset_index()
        bias_counts.columns = ["bias_label", "count"]
        fig_bias = px.bar(bias_counts, x="bias_label", y="count", color="bias_label")
        st.plotly_chart(fig_bias, use_container_width=True)

    st.markdown("**Credibility Score by Article**")
    fig_cred = px.bar(
        df,
        x="title",
        y="credibility_score",
        color="credibility_score",
        color_continuous_scale="RdYlGn",
        range_color=[0, 1]
    )
    fig_cred.update_layout(xaxis_tickangle=-30)
    st.plotly_chart(fig_cred, use_container_width=True)

    st.subheader("Article Details")
    for _, row in df.iterrows():
        with st.expander(f"{row['title']}"):
            c1, c2, c3 = st.columns(3)
            c1.write(f"**Sentiment:** {row['sentiment_label']} ({row['sentiment_score']:.2f})")
            c2.write(f"**Bias:** {row['bias_label']} ({row['bias_score']:.2f})")
            c3.write(f"**Credibility:** {row['credibility_score']:.2f} ({row['similar_articles_found']} corroborating sources)")
            st.write(f"**Summary:** {row['summary_text']}")
            if row["key_points"]:
                st.write("**Key Points:**")
                for kp in row["key_points"]:
                    st.write(f"- {kp}")
            st.write(f"[Read original article]({row['article_url']})")


def main():
    st.title("📰 Parallel Multi-Agent News Analyst")
    st.caption("Live sentiment, bias, summary, and cross-source fact-check analysis")

    if "reports" not in st.session_state:
        st.session_state["reports"] = None

    if st.button("Run Analysis", type="primary"):
        progress_placeholder = st.empty()
        with st.spinner("Running pipeline..."):
            reports = run_pipeline_sync(progress_placeholder)
        st.session_state["reports"] = reports
        progress_placeholder.empty()

    if st.session_state["reports"]:
        df = build_dataframe(st.session_state["reports"])
        render_dashboard(df)
    else:
        st.info("Click 'Run Analysis' to fetch and analyze the latest news articles.")


if __name__ == "__main__":
    main()
```

**How to run the dashboard (for future reference) — two terminals required:**

Terminal 1 (backend):
```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```

Terminal 2 (dashboard):
```cmd
streamlit run dashboard\app.py
```

---

## 6. Important Notes / Warnings for Future

- **Running the dashboard always requires TWO terminals open at the same time** — one running the FastAPI backend (`uvicorn api.main:app --reload --reload-dir api --port 8000`), one running Streamlit (`streamlit run dashboard\app.py`). If "Run Analysis" ever fails with a connection-refused error, check the backend terminal first.
- **Installing new packages can silently break existing ones via shared transitive dependencies.** Installing `streamlit` upgraded `starlette` (shared with `fastapi`) to a version incompatible with the already-installed `fastapi`. After adding any new major dependency to this project going forward, re-verify the FastAPI server still starts cleanly before continuing.
- **`fastapi` is now pinned at `0.141.1`** (upgraded from `0.115.4` during this phase) — if `requirements.txt` is regenerated/frozen in a future phase (e.g., before Docker packaging in Part C), make sure it reflects this newer version, not the older one from Phase 1/9.
- **The dashboard uses the synchronous `websocket-client` library** (same one used in Phase 9's `test_websocket.py`) rather than an async WebSocket client — this was a deliberate choice to keep the Streamlit script simple, since Streamlit's own execution model re-runs the whole script top-to-bottom on each interaction, and a blocking call inside `run_pipeline_sync()` is easier to reason about here than managing an event loop inside Streamlit.
- **`st.session_state["reports"]` persists results across Streamlit re-runs** — this is why the charts and article cards stay visible even after Streamlit's script re-executes for unrelated UI interactions (e.g., expanding a different article card), without needing to re-run the whole pipeline each time.
- **A credibility score of 0.00 across the board is expected behavior, not a bug**, whenever the scraped batch happens to contain articles on unrelated topics (no cross-source overlap for FactCheck to detect) — this was confirmed again in this phase's live run, consistent with the FactCheck Agent's design and prior test results from Phases 7 and 8.
- **Live RSS scraping means dashboard results will differ on every run** — this is expected and by design (same note as Phase 8); the dashboard should not be expected to show identical charts/articles across different runs.
- **Part 10 is not yet fully complete** — this document covers only **Part A (Dashboard)**. **Part B (MLflow)** and **Part C (Docker)** are still pending within Phase 10.

---

## Phase Progress Tracker

| Phase | What | Status |
|---|---|---|
| 1 | Project Setup & Environment | ✅ DONE |
| 2 | Core Data Models & Config | ✅ DONE |
| 3 | Agent 1 - Scraper Agent | ✅ DONE |
| 4 | Agent 2 - Sentiment Agent | ✅ DONE |
| 5 | Agent 3 - Bias Detection Agent | ✅ DONE |
| 6 | Agent 4 - Summarizer Agent | ✅ DONE |
| 7 | Agent 5 - FactCheck Agent | ✅ DONE |
| 8 | Orchestrator Agent + Parallel Execution | ✅ DONE |
| 9 | Merger Agent + FastAPI + WebSocket | ✅ DONE |
| 10A | Dashboard (Plotly + Streamlit) | ✅ DONE |
| 10B | MLflow | ⬅️ **NEXT** |
| 10C | Docker | Pending |
