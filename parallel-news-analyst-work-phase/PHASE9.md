# Phase 9 — Merger Agent + FastAPI + WebSocket

**Project:** Parallel Multi-Agent News Analyst
**Status:** ✅ DONE

---

## 1. Summary of What We Did

Phase 9 had two parts:

**Part 9A — Merger Agent** (`merger/merger_agent.py`): Combines the 4 separate result lists produced by the parallel agents (Sentiment, Bias, Summary, FactCheck) plus the original scraped articles into **one `FinalReport` object per article**. Matches records across all lists using `article_url` as the common key, using dict-based O(1) lookups per list (avoiding nested O(n²) loops). If any agent's result is missing for a given article, that field is safely set to `None` instead of raising an error.

**Part 9B — FastAPI + WebSocket** (`api/main.py`): Wraps the full pipeline (scrape → 4 parallel agents → merge) behind a `/ws/analyze` WebSocket endpoint. As the pipeline runs, progress updates are streamed live to the connected client (`started` → `scraping` → `scraping_done` → `analyzing` → `analyzing_done` → `merging` → `complete`), finishing with the full list of `FinalReport` objects sent as JSON.

### Concept — Simple Analogy

**Merger Agent** is like a **chief sub-editor**. Four different desks (Sentiment, Bias, Summary, FactCheck) each hand in their own separate report for a batch of stories. The chief sub-editor takes all 4 stacks of reports and assembles **one complete file per story** — matching each desk's report to the right story by its URL.

**FastAPI + WebSocket** is like a **live cricket score commentary**. Instead of the client staring at a blank "loading..." screen for over a minute, the server sends live commentary as the pipeline progresses — "Scraping started... 5 articles scraped... Running all 4 agents... Merging... Done!" — so the client always knows what stage the analysis is at, and finally receives the complete merged reports as one JSON payload.

---

## 2. Full Command Sequence (in exact order run)

### Part 9A — Merger Agent

```cmd
type nul > merger\__init__.py
type nul > merger\merger_agent.py
notepad merger\merger_agent.py
```
→ Ctrl+A → Delete → paste first version of code → Ctrl+S → close Notepad

```cmd
python -m py_compile merger\merger_agent.py
python merger\merger_agent.py
```
→ Crashed with a Pydantic `ValidationError` (see Section 4). Root cause required inspecting the actual `FinalReport` schema:

```cmd
findstr /n "class FinalReport" schemas\models.py
notepad schemas\models.py
```
→ Confirmed the real field names (`article_url`, `title`, `fact_check` — not `article`, `factcheck`).

```cmd
notepad merger\merger_agent.py
```
→ Ctrl+A → Delete → paste **corrected** code (matching real schema field names) → Ctrl+S → close Notepad

```cmd
python -m py_compile merger\merger_agent.py
python merger\merger_agent.py
```
→ Ran successfully (see Section 3).

### Part 9B — FastAPI + WebSocket

```cmd
type nul > api\__init__.py
type nul > api\main.py
notepad api\main.py
```
→ Ctrl+A → Delete → paste full code → Ctrl+S → close Notepad

```cmd
pip show fastapi uvicorn websockets
pip install fastapi uvicorn websockets --prefer-binary
python -m py_compile api\main.py
```

First server start attempt:
```cmd
uvicorn api.main:app --reload --port 8000
```
→ Left running in its own terminal. Opened a second terminal for testing:

```cmd
cd D:\project\parallel-news-analyst
venv\Scripts\activate
pip show websocket-client
pip install websocket-client --prefer-binary
type nul > test_websocket.py
notepad test_websocket.py
```
→ Ctrl+A → Delete → paste test script → Ctrl+S → close Notepad

```cmd
python test_websocket.py
```
→ Connection dropped mid-pipeline with a close-frame error (see Section 4) — caused by `--reload` picking up the newly created `test_websocket.py` file in the project root and restarting the server.

Fix: stopped the server (Ctrl+C) and restarted scoped to watch only the `api` folder:
```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```
→ (First restart attempt hit a stale port-in-use error from the previous server process not having fully released port 8000 yet — re-running the same command after the OS released the port worked cleanly.)

```cmd
python test_websocket.py
```
→ Ran the full pipeline end-to-end successfully over WebSocket (see Section 3).

---

## 3. Full Step-by-Step Walkthrough with Actual Output

### Part 9A — Merger Agent

#### Step 1 — Create `__init__.py` and `merger_agent.py`

```cmd
type nul > merger\__init__.py
type nul > merger\merger_agent.py
```

#### Step 2 — Open in Notepad, paste first version, save

```cmd
notepad merger\merger_agent.py
```

First version used `FinalReport(article=article, ..., factcheck=factcheck)`, assuming a nested `article` object and a `factcheck` field name — this assumption turned out to be wrong (see Step 4 below).

#### Step 3 — Syntax check and first test run (failed)

```cmd
python -m py_compile merger\merger_agent.py
python merger\merger_agent.py
```

**Actual terminal output (first attempt):**

```
2026-08-08 22:31:09,843 - INFO - Merged complete report for: https://bbc.com/a1
Traceback (most recent call last):
  File "D:\project\parallel-news-analyst\merger\merger_agent.py", line 122, in <module>
    final_reports = agent.merge(mock_articles, mock_sentiment, mock_bias, mock_summary, mock_factcheck)
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "D:\project\parallel-news-analyst\merger\merger_agent.py", line 81, in merge
    report = FinalReport(
             ^^^^^^^^^^^^
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\pydantic\main.py", line 212, in __init__
    validated_self = self.__pydantic_validator__.validate_python(data, self_instance=self)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
pydantic_core._pydantic_core.ValidationError: 2 validation errors for FinalReport
article_url
  Field required [type=missing, input_value={'article': namespace(url...imilar_sources=['CNN'])}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.9/v/missing
title
  Field required [type=missing, input_value={'article': namespace(url...imilar_sources=['CNN'])}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.9/v/missing

(venv) D:\project\parallel-news-analyst>
```

#### Step 4 — Diagnosed the real `FinalReport` schema

```cmd
findstr /n "class FinalReport" schemas\models.py
```

Output confirmed the class location, then opened the file to inspect it directly:

```cmd
notepad schemas\models.py
```

**Actual `FinalReport` definition found (from Phase 2):**

```python
class FinalReport(BaseModel):
    """Final merged output - Merger Agent's output"""
    article_url: str
    title: str
    sentiment: Optional[SentimentResult] = None
    bias: Optional[BiasResult] = None
    summary: Optional[SummaryResult] = None
    fact_check: Optional[FactCheckResult] = None
    generated_at: str = Field(default_factory=lambda: datetime.now().isoformat())
```

This revealed two incorrect assumptions in the first version of `merger_agent.py`:
1. `FinalReport` does **not** nest a full `article` object — it stores `article_url` and `title` as **flat, separate fields**.
2. The FactCheck field is named **`fact_check`** (with underscore), not `factcheck`.

#### Step 5 — Corrected the code

```cmd
notepad merger\merger_agent.py
```

Ctrl+A → Delete → pasted the corrected version, changing:
```python
report = FinalReport(
    article=article,
    sentiment=sentiment,
    bias=bias,
    summary=summary,
    factcheck=factcheck
)
```
to:
```python
report = FinalReport(
    article_url=url,
    title=article.title,
    sentiment=sentiment,
    bias=bias,
    summary=summary,
    fact_check=factcheck
)
```

Saved (Ctrl+S) and closed Notepad.

#### Step 6 — Syntax check and re-run (success)

```cmd
python -m py_compile merger\merger_agent.py
python merger\merger_agent.py
```

**Actual terminal output (fixed version):**

```
(venv) D:\project\parallel-news-analyst>python -m py_compile merger\merger_agent.py

(venv) D:\project\parallel-news-analyst>python merger\merger_agent.py
2026-08-08 22:33:28,862 - INFO - Merged complete report for: https://bbc.com/a1
2026-08-08 22:33:28,862 - WARNING - Article https://bbc.com/a2 missing results for: bias
2026-08-08 22:33:28,863 - INFO - Merge complete: 2 final reports created from 2 articles.

--- Final Reports ---
article_url='https://bbc.com/a1' title='Article A1' sentiment=SentimentResult(article_url='https://bbc.com/a1', sentiment_label='positive', sentiment_score=0.9) bias=BiasResult(article_url='https://bbc.com/a1', bias_label='center', bias_score=0.6) summary=SummaryResult(article_url='https://bbc.com/a1', summary='Summary A1', key_points=['point1']) fact_check=FactCheckResult(article_url='https://bbc.com/a1', similar_articles_found=1, credibility_score=0.5, similar_sources=['CNN']) generated_at='2026-08-08T22:33:28.862539'

article_url='https://bbc.com/a2' title='Article A2' sentiment=SentimentResult(article_url='https://bbc.com/a2', sentiment_label='negative', sentiment_score=0.8) bias=None summary=SummaryResult(article_url='https://bbc.com/a2', summary='Summary A2', key_points=['point2']) fact_check=FactCheckResult(article_url='https://bbc.com/a2', similar_articles_found=0, credibility_score=0.0, similar_sources=[]) generated_at='2026-08-08T22:33:28.863535'

(venv) D:\project\parallel-news-analyst>
```

Article a1 correctly shows all 4 fields fully populated; article a2 correctly shows `bias=None` (the deliberately missing test case), proving the None-fallback path works as designed. Merger logic confirmed correct.

---

### Part 9B — FastAPI + WebSocket

#### Step 1 — Create `__init__.py` and `main.py`

```cmd
type nul > api\__init__.py
type nul > api\main.py
```

#### Step 2 — Open in Notepad, paste full content

```cmd
notepad api\main.py
```

Ctrl+A → Delete → pasted full WebSocket API code → Ctrl+S → closed Notepad.

#### Step 3 — Confirmed packages installed

```cmd
pip show fastapi uvicorn websockets
pip install fastapi uvicorn websockets --prefer-binary
```

#### Step 4 — Syntax check

```cmd
python -m py_compile api\main.py
```

No output — no syntax errors.

#### Step 5 — First server start and WebSocket test (connection dropped)

```cmd
uvicorn api.main:app --reload --port 8000
```

Left this running in its own terminal window (`Uvicorn running on http://127.0.0.1:8000` confirmed).

In a **second** terminal:
```cmd
cd D:\project\parallel-news-analyst
venv\Scripts\activate
pip show websocket-client
pip install websocket-client --prefer-binary
type nul > test_websocket.py
notepad test_websocket.py
```

Ctrl+A → Delete → pasted the test script → Ctrl+S → closed Notepad.

```cmd
python test_websocket.py
```

**Actual terminal output (first attempt, connection dropped):**

```
(venv) D:\project\parallel-news-analyst>python test_websocket.py
Connected to WebSocket server.
[started] Pipeline started...
[scraping] Scraping articles from RSS feeds...
Error: fin=1 opcode=8 data=b'\x03\xf4'
Connection closed.

(venv) D:\project\parallel-news-analyst>
```

#### Step 6 — Diagnosed and fixed the dropped connection

**Root cause:** the close frame `data=b'\x03\xf4'` decodes to WebSocket close code **1012** ("Service Restart"). This happened because `uvicorn --reload` was watching the **entire project directory** for file changes — and creating `test_websocket.py` directly in the project root (to run the test) was picked up as a code change, triggering an **automatic server restart mid-pipeline**, which killed the in-progress WebSocket connection.

**Fix applied:** restarted the server scoped to watch only the `api/` folder, so files created elsewhere in the project (like `test_websocket.py` at the root) would no longer trigger a reload:

```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```

The very first attempt to restart with this command hit a secondary, unrelated issue — the previous server process hadn't fully released port 8000 yet:

```
ERROR:    [Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000): only one usage of each socket address (protocol/network address/port) is normally permitted
```

Re-running the exact same command once the OS released the port worked cleanly:

```
(venv) D:\project\parallel-news-analyst>uvicorn api.main:app --reload --reload-dir api --port 8000
INFO:     Will watch for changes in these directories: ['D:\\project\\parallel-news-analyst\\api']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [8580] using WatchFiles
2026-08-08 22:37:44,244 - INFO - Loading faiss with AVX2 support.
2026-08-08 22:37:44,261 - INFO - Successfully loaded faiss with AVX2 support.
INFO:     Started server process [7476]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

#### Step 7 — Re-ran the WebSocket test (full success)

```cmd
python test_websocket.py
```

**Actual terminal output (full pipeline over WebSocket, success):**

```
(venv) D:\project\parallel-news-analyst>python test_websocket.py
Connected to WebSocket server.
[started] Pipeline started...
[scraping] Scraping articles from RSS feeds...
[scraping_done] Scraped 5 articles.
[analyzing] Running sentiment, bias, summary, factcheck...
[analyzing_done] All 4 agents completed.
[merging] Merging results into final reports...
[complete] Analysis complete. 5 reports generated.

Total reports received: 5
Connection closed.

(venv) D:\project\parallel-news-analyst>
```

Every stage streamed correctly in order: `started` → `scraping` → `scraping_done` (5 articles) → `analyzing` → `analyzing_done` → `merging` → `complete` (5 reports), followed by a clean connection close. Server-side logs (viewed mid-run) also confirmed all 4 agents processing concurrently, matching the fan-out pattern already validated in Phase 8 — e.g., FactCheck completing all 5 articles' raw similarity scores well before Sentiment/Bias/Summarizer finished their (slower, Ollama/Transformers-based) work.

---

## 4. Final Working Code

### `merger/__init__.py`
Empty file (no content needed).

### `merger/merger_agent.py`

```python
import sys
import os
import logging
from typing import List, Optional

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from schemas.models import (
    NewsArticle,
    SentimentResult,
    BiasResult,
    SummaryResult,
    FactCheckResult,
    FinalReport
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class MergerAgent:
    """
    Merger Agent - Combines the 4 separate result lists (sentiment, bias,
    summary, factcheck) produced by the parallel agents, plus the original
    scraped articles, into ONE FinalReport object per article.

    Analogy: chief sub-editor - takes reports from 4 different desks and
    assembles a single complete "article file" per story.

    Matching strategy: every result type carries `article_url`, and every
    NewsArticle carries `url` - we match records across all lists using
    this URL as the common key (a dict-based O(1) lookup per list, so the
    whole merge is O(n) rather than O(n^2) nested loops).

    NOTE: FinalReport (schemas/models.py) does NOT nest the article object -
    it stores `article_url` and `title` directly as flat fields, and its
    FactCheckResult field is named `fact_check` (with underscore), not
    `factcheck`. Field names below match that schema exactly.
    """

    def merge(
        self,
        articles: List[NewsArticle],
        sentiment_results: List[SentimentResult],
        bias_results: List[BiasResult],
        summary_results: List[SummaryResult],
        factcheck_results: List[FactCheckResult]
    ) -> List[FinalReport]:
        """
        Returns one FinalReport per article. If a particular agent's result
        is missing for some article's URL (e.g. that agent failed for that
        one article), the corresponding field is set to None rather than
        raising - so one missing piece never blocks the whole report.
        """
        # Build url -> result lookup dicts for O(1) matching
        sentiment_map = {r.article_url: r for r in sentiment_results}
        bias_map = {r.article_url: r for r in bias_results}
        summary_map = {r.article_url: r for r in summary_results}
        factcheck_map = {r.article_url: r for r in factcheck_results}

        reports: List[FinalReport] = []

        for article in articles:
            url = article.url

            sentiment = sentiment_map.get(url)
            bias = bias_map.get(url)
            summary = summary_map.get(url)
            factcheck = factcheck_map.get(url)

            missing = []
            if sentiment is None:
                missing.append("sentiment")
            if bias is None:
                missing.append("bias")
            if summary is None:
                missing.append("summary")
            if factcheck is None:
                missing.append("factcheck")

            if missing:
                logger.warning(f"Article {url} missing results for: {', '.join(missing)}")
            else:
                logger.info(f"Merged complete report for: {url}")

            report = FinalReport(
                article_url=url,
                title=article.title,
                sentiment=sentiment,
                bias=bias,
                summary=summary,
                fact_check=factcheck
            )
            reports.append(report)

        logger.info(f"Merge complete: {len(reports)} final reports created from {len(articles)} articles.")
        return reports


if __name__ == "__main__":
    # Quick standalone test using mock data (matching by URL, including one
    # deliberately "missing" result to prove the None-fallback path works)
    from types import SimpleNamespace

    mock_articles = [
        SimpleNamespace(url="https://bbc.com/a1", title="Article A1", source="BBC"),
        SimpleNamespace(url="https://bbc.com/a2", title="Article A2", source="BBC"),
    ]

    mock_sentiment = [
        SentimentResult(article_url="https://bbc.com/a1", sentiment_label="positive", sentiment_score=0.9),
        SentimentResult(article_url="https://bbc.com/a2", sentiment_label="negative", sentiment_score=0.8),
    ]
    mock_bias = [
        BiasResult(article_url="https://bbc.com/a1", bias_label="center", bias_score=0.6),
        # a2 bias result intentionally missing, to test the None-fallback path
    ]
    mock_summary = [
        SummaryResult(article_url="https://bbc.com/a1", summary="Summary A1", key_points=["point1"]),
        SummaryResult(article_url="https://bbc.com/a2", summary="Summary A2", key_points=["point2"]),
    ]
    mock_factcheck = [
        FactCheckResult(article_url="https://bbc.com/a1", similar_articles_found=1, credibility_score=0.5, similar_sources=["CNN"]),
        FactCheckResult(article_url="https://bbc.com/a2", similar_articles_found=0, credibility_score=0.0, similar_sources=[]),
    ]

    agent = MergerAgent()
    final_reports = agent.merge(mock_articles, mock_sentiment, mock_bias, mock_summary, mock_factcheck)

    print("\n--- Final Reports ---")
    for r in final_reports:
        print(r)
        print()
```

### `api/__init__.py`
Empty file (no content needed).

### `api/main.py`

```python
import sys
import os
import logging
import asyncio

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from agents.scraper.scraper_agent import ScraperAgent
from agents.sentiment.sentiment_agent import SentimentAgent
from agents.bias.bias_agent import BiasAgent
from agents.summarizer.summarizer_agent import SummarizerAgent
from agents.factcheck.factcheck_agent import FactCheckAgent
from merger.merger_agent import MergerAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Parallel Multi-Agent News Analyst API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "ok", "message": "News Analyst API is running. Connect to /ws/analyze for live analysis."}


@app.websocket("/ws/analyze")
async def analyze_ws(websocket: WebSocket):
    """
    Runs the full pipeline (scrape -> 4 parallel agents -> merge) and
    streams progress updates over WebSocket as each stage completes,
    finishing with the full list of FinalReport objects as JSON.

    NOTE: the underlying agents (ScraperAgent.scrape_all_feeds(), etc.) are
    SYNCHRONOUS (blocking) functions - built that way in Phases 3-7. Running
    them directly inside this async function would block the event loop and
    freeze the WebSocket connection. So each blocking call is run inside
    `asyncio.get_event_loop().run_in_executor(None, ...)`, which runs it in
    a background thread and lets the event loop stay responsive.
    """
    await websocket.accept()
    logger.info("WebSocket client connected.")

    loop = asyncio.get_event_loop()

    try:
        await websocket.send_json({"stage": "started", "message": "Pipeline started..."})

        # --- Scrape ---
        await websocket.send_json({"stage": "scraping", "message": "Scraping articles from RSS feeds..."})
        scraper = ScraperAgent()
        articles = await loop.run_in_executor(None, scraper.scrape_all_feeds)
        await websocket.send_json({
            "stage": "scraping_done",
            "message": f"Scraped {len(articles)} articles.",
            "count": len(articles)
        })

        if not articles:
            await websocket.send_json({"stage": "error", "message": "No articles scraped. Aborting."})
            await websocket.close()
            return

        # --- 4 parallel agents ---
        await websocket.send_json({"stage": "analyzing", "message": "Running sentiment, bias, summary, factcheck..."})

        sentiment_agent = SentimentAgent()
        bias_agent = BiasAgent()
        summarizer_agent = SummarizerAgent()
        factcheck_agent = FactCheckAgent()

        # Run all 4 agent batches concurrently using asyncio.gather + run_in_executor,
        # mirroring the fan-out pattern from the LangGraph orchestrator (Phase 8).
        sentiment_task = loop.run_in_executor(None, sentiment_agent.analyze_batch, articles)
        bias_task = loop.run_in_executor(None, bias_agent.analyze_batch, articles)
        summary_task = loop.run_in_executor(None, summarizer_agent.summarize_batch, articles)
        factcheck_task = loop.run_in_executor(None, factcheck_agent.check_batch, articles)

        sentiment_results, bias_results, summary_results, factcheck_results = await asyncio.gather(
            sentiment_task, bias_task, summary_task, factcheck_task
        )

        await websocket.send_json({"stage": "analyzing_done", "message": "All 4 agents completed."})

        # --- Merge ---
        await websocket.send_json({"stage": "merging", "message": "Merging results into final reports..."})
        merger = MergerAgent()
        final_reports = merger.merge(articles, sentiment_results, bias_results, summary_results, factcheck_results)

        # --- Send final result ---
        reports_json = [r.model_dump() for r in final_reports]
        await websocket.send_json({
            "stage": "complete",
            "message": f"Analysis complete. {len(final_reports)} reports generated.",
            "reports": reports_json
        })

        logger.info(f"WebSocket pipeline complete. {len(final_reports)} reports sent.")

    except WebSocketDisconnect:
        logger.warning("WebSocket client disconnected before pipeline finished.")
    except Exception as e:
        logger.error(f"WebSocket pipeline failed: {e}")
        try:
            await websocket.send_json({"stage": "error", "message": str(e)})
        except Exception:
            pass  # client may already be gone
    finally:
        try:
            await websocket.close()
        except Exception:
            pass  # already closed
        logger.info("WebSocket connection closed.")
```

### `test_websocket.py` (project root — standalone test script, not part of the deliverable app)

```python
import websocket
import json

def on_message(ws, message):
    data = json.loads(message)
    stage = data.get("stage")
    msg = data.get("message")
    print(f"[{stage}] {msg}")
    if stage == "complete":
        print(f"\nTotal reports received: {len(data.get('reports', []))}")
        ws.close()
    elif stage == "error":
        ws.close()

def on_error(ws, error):
    print(f"Error: {error}")

def on_close(ws, close_status_code, close_msg):
    print("Connection closed.")

def on_open(ws):
    print("Connected to WebSocket server.")

if __name__ == "__main__":
    ws = websocket.WebSocketApp(
        "ws://127.0.0.1:8000/ws/analyze",
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    ws.run_forever()
```

**How to start the server (for future reference):**

```cmd
uvicorn api.main:app --reload --reload-dir api --port 8000
```

**How to run the test client (in a second terminal, with venv activated):**

```cmd
python test_websocket.py
```

---

## 5. Errors Faced & How We Solved Them

**Error 1 (Merger Agent): Pydantic `ValidationError` — `article_url` and `title` fields required**

- **Symptom:** `FinalReport(...)` construction raised `pydantic_core._pydantic_core.ValidationError: 2 validation errors for FinalReport` with `article_url` and `title` both reported as `Field required [type=missing]`.
- **Root cause:** The first version of `merger_agent.py` assumed `FinalReport` nested a full `article` object (`FinalReport(article=article, ...)`) and used the field name `factcheck`. The actual schema (from Phase 2, `schemas/models.py`) stores `article_url` and `title` as **flat top-level fields**, and names the FactCheck field **`fact_check`** (with underscore) — neither assumption matched reality.
- **Fix:** Inspected the real schema directly (`findstr /n "class FinalReport" schemas\models.py` then `notepad schemas\models.py`) rather than guessing, then corrected the `FinalReport(...)` construction call to use `article_url=url, title=article.title, ..., fact_check=factcheck`.
- **Lesson recorded for future phases:** always verify the actual Pydantic schema field names directly from `schemas/models.py` before writing code that constructs those objects, rather than assuming based on naming conventions used elsewhere in the project (e.g., other agents' `FooResult` classes all use `factcheck`-style single-word attribute access via `.credibility_score` etc., which doesn't necessarily predict the exact key name pattern in a differently-authored composite schema like `FinalReport`).

**Error 2 (FastAPI/WebSocket): WebSocket connection dropped mid-pipeline with close code 1012 ("Service Restart")**

- **Symptom:** `test_websocket.py` connected fine and received the first two progress messages (`started`, `scraping`), then abruptly received `Error: fin=1 opcode=8 data=b'\x03\xf4'` (a close frame) and the connection closed before the pipeline finished.
- **Root cause:** The server was started with `uvicorn api.main:app --reload --port 8000`, which by default watches the **entire project directory** for file changes and auto-restarts the server whenever anything changes. Creating `test_websocket.py` directly in the project root (`D:\project\parallel-news-analyst\`) to run the test was detected as a code change, triggering an automatic reload **while the pipeline was still mid-flight**, which killed the WebSocket connection (close code `1012` = server-initiated restart).
- **Fix:** Restarted the server scoped to only watch the `api/` folder for changes, so files created elsewhere in the project (like the root-level test script) no longer trigger unwanted reloads:
  ```cmd
  uvicorn api.main:app --reload --reload-dir api --port 8000
  ```
- **Secondary hiccup during the fix:** the very first attempt to restart with the new command hit `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000): only one usage of each socket address...` because the previous server process hadn't fully released port 8000 yet. Re-running the identical command once Windows released the port resolved it — no code change was needed for this part, just a retry after a short wait.
- **Result after fix:** full pipeline ran end-to-end over WebSocket without interruption — all 7 progress stages streamed correctly, ending in `complete` with 5 reports.

---

## 6. Important Notes / Warnings for Future

- **Always verify actual Pydantic schema field names from `schemas/models.py` directly** before writing any code that constructs a model instance — don't assume field names based on patterns from other, similarly-named classes in the project. `findstr /n "class ClassName" schemas\models.py` is a fast way to locate the class before opening the file.
- **`uvicorn --reload` watches the entire project directory by default.** Any file created or edited anywhere in the project tree (even unrelated helper/test scripts placed at the project root) can trigger an unwanted server restart. Going forward, **always use `--reload-dir api`** (or move test/helper scripts outside the watched path, e.g. into a `scripts/` folder that's excluded) when running the API server with reload enabled during active development/testing.
- **A `--reload` restart mid-request kills any in-flight WebSocket connections** with close code 1012 — if a WebSocket test ever drops unexpectedly with this exact close code again in the future (in this project or others), check first whether a file change accidentally triggered a reload before assuming it's a logic bug in the endpoint itself.
- **Port-in-use errors after stopping a uvicorn server can be transient** — Windows may take a moment to fully release a bound port after a process exits. If `Errno 10048` appears immediately after restarting uvicorn, waiting a few seconds and re-running the identical command is often sufficient before assuming something is misconfigured.
- **Merger Agent gracefully handles partial/missing results.** If any one of the 4 parallel agents fails for a specific article (e.g., a network hiccup causes FactCheck to skip one URL), `MergerAgent.merge()` will still produce a complete `FinalReport` for that article with the missing field set to `None`, rather than dropping the whole article or crashing. This was explicitly tested via the mock "a2 has no bias result" case.
- **The WebSocket endpoint runs all synchronous/blocking agent methods via `run_in_executor`** rather than calling them directly — this is necessary because none of the agent classes (Scraper, Sentiment, Bias, Summarizer, FactCheck) were written as `async` functions in Phases 3-7. Calling a blocking function directly inside an `async def` FastAPI route would freeze the event loop and block **all** connected WebSocket clients, not just the current one. If any of these agents are ever rewritten to be natively async in a future phase, this wrapping could be removed — but for now it's required.
- **The 4 agents inside the WebSocket handler are fan-out/fan-in via `asyncio.gather()` + `run_in_executor`**, mirroring the same concurrency pattern already validated with LangGraph in Phase 8 — this was a deliberate design choice to keep the WebSocket API's behavior consistent with the standalone Orchestrator, even though the underlying mechanism (asyncio executor threads vs. LangGraph's Pregel runtime) is different.
- **`test_websocket.py` is a standalone testing utility, not part of the shipped API** — it lives at the project root only for convenience during Phase 9 testing. Consider moving it into a `tests/` or `scripts/` folder in a later phase to keep the project root clean and to avoid any future `--reload` watch-path surprises if `--reload-dir` is ever changed back to the project root.
- **CORS is currently wide open** (`allow_origins=["*"]`) in `api/main.py` — acceptable for local development, but should be tightened to specific origins before any real deployment (Docker/production phase, i.e. Phase 10 or beyond).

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
| 8 | Orchestrator Agent + Parallel Execution (LangGraph fan-out/fan-in) | ✅ DONE |
| 9 | Merger Agent + FastAPI + WebSocket | ✅ DONE |
| 10 | Dashboard (Plotly) + MLflow + Docker | ⬅️ **NEXT** |
