# Phase 10 (Part B) — MLflow Integration

**Project:** Parallel Multi-Agent News Analyst
**Status:** ✅ DONE (Part B of 3 — Part C: Docker still pending)

---

## 1. Summary of What We Did

Integrated **MLflow** into the Orchestrator (`orchestrator/orchestrator.py`, built in Phase 8) so that every full pipeline run is automatically logged as an MLflow run — capturing configuration parameters and performance/quality metrics for later comparison across runs.

**What gets logged on every run:**

**Params** (configuration used for this run):
- `ollama_model` — the Ollama model used by Bias and Summarizer agents (e.g. `llama3.1`)
- `embedding_model` — the Sentence-Transformers model used by FactCheck Agent (`all-MiniLM-L6-v2`)
- `similarity_threshold` — FactCheck Agent's tuned cosine similarity threshold (`0.35`, from Phase 7)

**Metrics** (measured outcomes of this run):
- `scrape_time_sec`, `sentiment_time_sec`, `bias_time_sec`, `summarize_time_sec`, `factcheck_time_sec` — per-node timing
- `total_time_sec` — full pipeline duration
- `articles_scraped_count` — how many articles were processed
- `avg_sentiment_score`, `avg_bias_score`, `avg_credibility_score` — batch-level quality health-check averages

Uses the existing `config.py` settings from Phase 2 (`MLFLOW_TRACKING_URI = "./mlruns"`, `MLFLOW_EXPERIMENT_NAME = "news_analyst_pipeline"`) — no new config was needed.

### Concept — Simple Analogy

MLflow is like a **pipeline run's logbook**. Every time the pipeline runs, key facts about that run — how many articles were scraped, how long each stage took, what the average sentiment/credibility looked like — get automatically written into a logbook (the MLflow tracking store). This makes it possible to look back and compare runs later: "Why was today's credibility score lower than usual?" becomes an answerable question by browsing the MLflow UI instead of hunting through old terminal output.

---

## 2. Full Command Sequence (in exact order run)

```cmd
pip show mlflow
pip install mlflow --prefer-binary
```

```cmd
python -c "import mlflow; print(mlflow.__version__)"
findstr /n "MLFLOW" config.py
```
→ Confirmed MLflow `2.17.2` installed, and `config.py` already had `MLFLOW_TRACKING_URI` and `MLFLOW_EXPERIMENT_NAME` from Phase 2.

```cmd
notepad orchestrator\orchestrator.py
```
→ Ctrl+A → Delete → paste first version (MLflow logging added, with `import mlflow` at the top of the file) → Ctrl+S → close Notepad

```cmd
python -m py_compile orchestrator\orchestrator.py
python orchestrator\orchestrator.py
```
→ Crashed with `OSError: [WinError 1114]` loading `torch\lib\c10.dll` (see Section 4, Error 1). Diagnosed via:
```cmd
pip show numpy torch
python -c "import torch; print(torch.__version__)"
pip show numpy | findstr "Version"
```
→ numpy was fine (`1.26.4`); fixed by force-reinstalling torch:
```cmd
pip install --force-reinstall --no-cache-dir torch
python -c "import torch; print(torch.__version__); print('OK')"
python -c "from agents.sentiment.sentiment_agent import SentimentAgent; print('Sentiment agent import OK')"
```
→ Standalone imports passed, but running the full orchestrator still crashed with the same DLL error — root-caused to **import order** (see Section 4, Error 1). Fixed by moving `import mlflow` to a local import inside `log_run_to_mlflow()`:
```cmd
notepad orchestrator\orchestrator.py
```
→ Ctrl+A → Delete → paste updated code (local `mlflow` import) → Ctrl+S → close Notepad

```cmd
python -m py_compile orchestrator\orchestrator.py
python orchestrator\orchestrator.py
```
→ DLL crash fixed, pipeline ran, but crashed at the very end with `langgraph.errors.InvalidUpdateError: At key 'node_timings': Can receive only one value per step` (see Section 4, Error 2). Fixed by replacing the shared `node_timings` dict with individual per-node timing keys:
```cmd
notepad orchestrator\orchestrator.py
```
→ Ctrl+A → Delete → paste final corrected code → Ctrl+S → close Notepad

```cmd
python -m py_compile orchestrator\orchestrator.py
python orchestrator\orchestrator.py
```
→ Ran successfully but scraped 0 articles this particular run (transient RSS issue, not a bug) — still logged an MLflow run correctly. Re-ran to confirm with real data:
```cmd
python orchestrator\orchestrator.py
```
→ Full success: 5 articles, all 4 agents completed, MLflow run logged (see Section 3).

```cmd
mlflow ui --backend-store-uri ./mlruns
```
→ Verified both runs appear in the MLflow UI with correct params and metrics (see Section 3).

---

## 3. Full Step-by-Step Walkthrough with Actual Output

### Step 1 — Installed MLflow

```cmd
pip show mlflow
pip install mlflow --prefer-binary
```

Install completed with a dependency-resolver **warning** (not an error) about `protobuf` version conflicts with unrelated packages (`autogen-core`, `opentelemetry-proto`) already present in the same venv from earlier, unrelated projects:

```
autogen-core 0.4.0.dev8 requires protobuf~=4.25.1, but you have protobuf 5.29.6 which is incompatible.
opentelemetry-proto 1.27.0 requires protobuf<5.0,>=3.19, but you have protobuf 5.29.6 which is incompatible.
Successfully installed protobuf-5.29.6
```

This warning was safely ignored — `autogen-core` and `opentelemetry-proto` are not used anywhere in this project.

### Step 2 — Confirmed MLflow install and existing config

```cmd
python -c "import mlflow; print(mlflow.__version__)"
```
Output: `2.17.2`

```cmd
findstr /n "MLFLOW" config.py
```
Output:
```
30:    MLFLOW_TRACKING_URI: str = "./mlruns"
31:    MLFLOW_EXPERIMENT_NAME: str = "news_analyst_pipeline"
```

Both settings already existed from Phase 2 — no changes needed to `config.py`.

### Step 3 — First version of `orchestrator.py` with MLflow logging (top-level import)

```cmd
notepad orchestrator\orchestrator.py
```

Added `import mlflow` at the **top of the file** (alongside the other imports), plus a shared `node_timings: dict` field in `PipelineState`, plus a new `log_run_to_mlflow()` function called after `app.invoke()` completes.

### Step 4 — Syntax check and first run (crashed with a torch DLL error)

```cmd
python -m py_compile orchestrator\orchestrator.py
python orchestrator\orchestrator.py
```

**Actual terminal output (crash):**

```
Traceback (most recent call last):
  File "D:\project\parallel-news-analyst\orchestrator\orchestrator.py", line 14, in <module>
    from agents.sentiment.sentiment_agent import SentimentAgent
  File "D:\project\parallel-news-analyst\agents\sentiment\sentiment_agent.py", line 11, in <module>
    from transformers import pipeline
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\transformers\__init__.py", line 26, in <module>
    from . import dependency_versions_check
  ...
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\torch\__init__.py", line 288, in <module>
    _load_dll_libraries()
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\torch\__init__.py", line 271, in _load_dll_libraries
    raise err
OSError: [WinError 1114] A dynamic link library (DLL) initialization routine failed. Error loading "D:\project\parallel-news-analyst\venv\Lib\site-packages\torch\lib\c10.dll" or one of its dependencies.
```

### Step 5 — Diagnosed the torch DLL error (first hypothesis: numpy version)

```cmd
pip show numpy torch
python -c "import torch; print(torch.__version__)"
```

torch imported fine **standalone** (`2.13.0+cpu`), ruling out a fully broken torch install.

```cmd
pip show numpy | findstr "Version"
```

Output: `Version: 1.26.4` — a compatible version for torch, ruling out the numpy-2.x-ABI-mismatch hypothesis.

### Step 6 — Force-reinstalled torch (partial fix attempt)

```cmd
pip install --force-reinstall --no-cache-dir torch
```

Completed with the same (harmless, unrelated) `protobuf`/`autogen-core` dependency warning as Step 1, plus:
```
Successfully installed MarkupSafe-3.0.3 filelock-3.32.2 fsspec-2026.7.0 jinja2-3.1.6 mpmath-1.3.0 networkx-3.6.1 setuptools-84.0.0 sympy-1.14.0 torch-2.13.0 typing-extensions-4.16.0
```

```cmd
python -c "import torch; print(torch.__version__); print('OK')"
python -c "from agents.sentiment.sentiment_agent import SentimentAgent; print('Sentiment agent import OK')"
```

Both commands passed cleanly (`Sentiment agent import OK` printed twice on repeated checks). This confirmed torch and the sentiment agent module were both individually healthy.

### Step 7 — Re-ran the full orchestrator (still crashed — real root cause found)

```cmd
python orchestrator\orchestrator.py
```

**Crashed again with the exact same `OSError: [WinError 1114]`**, even though the standalone checks in Step 6 had just passed. This was the key clue: `SentimentAgent` imports fine in isolation, but fails specifically when imported as part of `orchestrator.py`.

**Root cause identified:** `orchestrator.py` had `import mlflow` placed at the **top of the file**, before the agent imports. MLflow pulls in `pandas`/`pyarrow`/`scipy` as dependencies, which load a specific native BLAS DLL into the process early. When `torch` (loaded later, via `sentiment_agent.py`'s `from transformers import pipeline`) then tries to load its own native DLL (`torch\lib\c10.dll`), it silently conflicts with the already-loaded BLAS DLL — a classic Windows "DLL hell" scenario caused purely by **import order**, not by any package being actually broken or incompatible.

### Step 8 — Fixed by making the `mlflow` import local (deferred)

```cmd
notepad orchestrator\orchestrator.py
```

Removed `import mlflow` from the top of the file entirely, and added `import mlflow` as a **local import inside `log_run_to_mlflow()`** instead — so `mlflow` (and its BLAS-DLL-loading dependencies) is only imported **after** all the agent modules (and therefore `torch`) have already been fully loaded and initialized.

### Step 9 — Syntax check and re-run (DLL error fixed, new error appeared)

```cmd
python -m py_compile orchestrator\orchestrator.py
python orchestrator\orchestrator.py
```

The DLL crash was gone — the pipeline ran through scraping and all 4 parallel agents successfully. But it then crashed at the very end, during `app.invoke()`:

**Actual terminal output (relevant tail):**

```
2026-08-09 12:03:02,625 - INFO - [NODE: bias] Done. 5 results in 163.4s
2026-08-09 12:03:27,385 - INFO - [NODE: summarize] Done. 5 results in 188.1s
Traceback (most recent call last):
  File "D:\project\parallel-news-analyst\orchestrator\orchestrator.py", line 223, in <module>
    final_state = app.invoke({
  ...
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\channels\last_value.py", line 47, in update
    raise InvalidUpdateError(msg)
langgraph.errors.InvalidUpdateError: At key 'node_timings': Can receive only one value per step. Use an Annotated key to handle multiple values.
For troubleshooting, visit: https://python.langchain.com/docs/troubleshooting/errors/INVALID_CONCURRENT_GRAPH_UPDATE
```

### Step 10 — Diagnosed and fixed the `InvalidUpdateError`

**Root cause:** `sentiment_node`, `bias_node`, `summarize_node`, and `factcheck_node` all run **in parallel** (the fan-out pattern from Phase 8). Each of these nodes was reading and writing to the **same shared state key**, `node_timings` (a dict), to record its own duration. LangGraph's default state channel only accepts **one write per key per graph "step"** — since all 4 parallel nodes tried to write to `node_timings` in the same step, LangGraph couldn't determine which write should "win" and raised `InvalidUpdateError`.

**Fix applied:** replaced the single shared `node_timings: dict` field with **five separate, individually-named state keys** — `scrape_time_sec`, `sentiment_time_sec`, `bias_time_sec`, `summarize_time_sec`, `factcheck_time_sec` — one per node. Since no two parallel nodes ever write to the *same* key anymore, the conflict is structurally impossible. `log_run_to_mlflow()` was updated to read these five individual keys directly instead of iterating over a shared dict.

```cmd
notepad orchestrator\orchestrator.py
```

Ctrl+A → Delete → pasted the corrected version → Ctrl+S → closed Notepad.

### Step 11 — Syntax check and re-run (success, but 0 articles scraped)

```cmd
python -m py_compile orchestrator\orchestrator.py
python orchestrator\orchestrator.py
```

**Actual terminal output (tail):**

```
2026-08-09 12:08:15,082 - INFO - [NODE: sentiment] Done. 0 results in 81.2s
2026-08-09 12:08:18,117 - WARNING - No articles provided to FactCheckAgent.
2026-08-09 12:08:18,118 - INFO - [NODE: factcheck] Done. 0 results in 84.2s
2026-08-09 12:08:18,120 - INFO - [NODE: aggregate] All parallel branches complete. Summary:
2026-08-09 12:08:18,120 - INFO -   Articles scraped:      0
2026-08-09 12:08:18,120 - INFO -   Sentiment results:     0
2026-08-09 12:08:18,120 - INFO -   Bias results:          0
2026-08-09 12:08:18,120 - INFO -   Summary results:       0
2026-08-09 12:08:18,121 - INFO -   FactCheck results:     0

--- Pipeline Complete ---
Total time: 169.0s
Pipeline complete flag: True
Articles scraped: 0
Sentiment results: 0
Bias results: 0
Summary results: 0
FactCheck results: 0
2026/08/09 12:08:18 INFO mlflow.tracking.fluent: Experiment with name 'news_analyst_pipeline' does not exist. Creating a new experiment.
2026-08-09 12:08:19,900 - INFO - MLflow run logged successfully.
2026-08-09 12:08:19,900 - INFO -   Tracking URI: ./mlruns
2026-08-09 12:08:19,901 - INFO -   Experiment:   news_analyst_pipeline
```

Both the `InvalidUpdateError` and the DLL error were now fully resolved — the pipeline completed end-to-end and MLflow logged a run successfully (auto-creating the `news_analyst_pipeline` experiment on its first-ever run). However, this particular run scraped **0 articles** — a transient RSS feed issue (e.g., a temporarily empty or unreachable feed at that moment), not a code bug, since the Scraper Agent had already been proven reliable in Phases 3, 8, and 9.

### Step 12 — Re-ran to confirm with real article data

```cmd
python orchestrator\orchestrator.py
```

**Actual terminal output (tail, full success):**

```
2026-08-09 12:12:20,412 - INFO - [NODE: factcheck] Done. 5 results in 85.4s
2026-08-09 12:13:38,936 - INFO - [NODE: bias] Done. 5 results in 163.9s
2026-08-09 12:14:04,408 - INFO - [NODE: summarize] Done. 5 results in 189.4s
2026-08-09 12:14:04,409 - INFO - [NODE: aggregate] All parallel branches complete. Summary:
2026-08-09 12:14:04,409 - INFO -   Articles scraped:      5
2026-08-09 12:14:04,409 - INFO -   Sentiment results:     5
2026-08-09 12:14:04,409 - INFO -   Bias results:          5
2026-08-09 12:14:04,409 - INFO -   Summary results:       5
2026-08-09 12:14:04,409 - INFO -   FactCheck results:     5

--- Pipeline Complete ---
Total time: 294.7s
Pipeline complete flag: True
Articles scraped: 5
Sentiment results: 5
Bias results: 5
Summary results: 5
FactCheck results: 5
2026-08-09 12:14:05,640 - INFO - MLflow run logged successfully.
2026-08-09 12:14:05,640 - INFO -   Tracking URI: ./mlruns
2026-08-09 12:14:05,640 - INFO -   Experiment:   news_analyst_pipeline

--- Sample: First article (https://www.bbc.co.uk/news/articles/c20d8qre98do?at_medium=RSS&at_campaign=rss) across all agents ---
Sentiment: article_url='https://www.bbc.co.uk/news/articles/c20d8qre98do?at_medium=RSS&at_campaign=rss' sentiment_label='negative' sentiment_score=0.967
Bias: article_url='https://www.bbc.co.uk/news/articles/c20d8qre98do?at_medium=RSS&at_campaign=rss' bias_label='left' bias_score=0.85
Summary: article_url='...' summary='Palestinian families in the West Bank face land expropriation by Israeli authorities for a new national park...' key_points=['450 acres of Palestinian land are being taken by Israel', 'Typically, Palestinian landowners receive minimal or no payment for expropriated land', 'Landowners may refuse compensation to maintain ownership claims']
FactCheck: article_url='...' similar_articles_found=0 credibility_score=0.0 similar_sources=[]
```

Full success: 5 articles scraped, all 4 agents produced 5/5 results each, pipeline completed in 294.7s (slower than Phase 8's ~76s baseline — likely due to models reloading fresh after the earlier `torch --force-reinstall`, and no model-caching between separate process runs), and MLflow logged the run successfully.

### Step 13 — Verified results in the MLflow UI

```cmd
mlflow ui --backend-store-uri ./mlruns
```

First attempt showed `INFO:waitress:Serving on http://127.0.0.1:5000` in the terminal, but the browser did not respond when navigating to that address. Confirmed the MLflow server itself was fine by trying an alternate port (as a troubleshooting step), then re-confirmed the original port worked correctly on a subsequent browser attempt — the experiments list loaded successfully at `http://127.0.0.1:5000`.

**Confirmed in the MLflow UI:**
- The `news_analyst_pipeline` experiment listed **2 runs**: `peaceful-hound-974` (the 0-article run) and `likeable-gull-329` (the 5-article run), both marked "Finished" with green checkmarks.
- Opening `likeable-gull-329`'s Overview page showed:
  - **Details:** Status `Finished`, Source `orchestrator\orchestrator.py`, correct Run ID and Experiment ID, Created by `PrakashV`.
  - **Parameters (3):** `embedding_model` = `all-MiniLM-L6-v2`, `ollama_model` = `llama3.1`, `similarity_threshold` = `0.35`.
  - **Metrics (10):** `articles_scraped_count` = `5`, `avg_bias_score` = `0.66`, `avg_credibility_score` = `0`, `avg_sentiment_score` = `0.9886`, `bias_time_sec` = `163.93`, `factcheck_time_sec` = `85.4`, `scrape_time_sec` = `105.32`, `sentiment_time_sec` = `83.52`, `summarize_time_sec` = `189.4`, `total_time_sec` = `294.75`.

All params and metrics matched the terminal output exactly, confirming the MLflow integration logs complete and accurate data for every pipeline run.

---

## 4. Errors Faced & How We Solved Them

**Error 1: `OSError: [WinError 1114] ... Error loading "...torch\lib\c10.dll"` — caused by import order, not a broken install**

- **Symptom:** running `orchestrator.py` crashed deep inside `transformers` → `torch`'s DLL loading step, even though `torch` and the `SentimentAgent` module both imported perfectly fine when tested **standalone** in isolated `python -c "..."` commands.
- **False leads investigated first:** checked `numpy` version (fine, `1.26.4`, compatible with torch), and force-reinstalled `torch` entirely (`pip install --force-reinstall --no-cache-dir torch`) — neither of these fixed the crash when run through the full `orchestrator.py`, even though standalone checks passed after the reinstall. This was the strongest clue that the problem was **not** a corrupted install, but something specific to how `orchestrator.py` combined its imports.
- **Real root cause:** `orchestrator.py` had `import mlflow` at the **top of the file**, executed *before* the agent imports (which eventually trigger `torch`'s native DLL loading via `transformers`). MLflow's own dependencies (`pandas`/`pyarrow`/`scipy`) load a specific native BLAS DLL into the process early. When `torch` later tried to load its own native DLL (`c10.dll`), the two silently conflicted — a Windows-specific "DLL hell" scenario driven purely by **which library's native DLLs get loaded into the process first**.
- **Fix:** moved `import mlflow` out of the module-level imports entirely, and placed it as a **local import inside `log_run_to_mlflow()`** — the one function that actually needs it. This guarantees `mlflow` (and its BLAS DLL) is only loaded **after** all the agent modules (and `torch`) have already fully initialized, eliminating the conflict.
- **Lesson recorded for future phases:** when adding a new top-level import to a file that already imports `torch`/`transformers` (directly or via an agent module), consider whether that new import brings in native/compiled dependencies (numpy-adjacent libraries like `pandas`, `scipy`, `pyarrow` are common culprits) that could load conflicting DLLs. If a crash like this recurs when a file imports fine standalone but not as part of a larger import chain, suspect import order first, not a broken install — reinstalling packages is unlikely to fix a pure ordering issue.

**Error 2: `langgraph.errors.InvalidUpdateError: At key 'node_timings': Can receive only one value per step`**

- **Symptom:** after fixing Error 1, the pipeline ran scraping and all 4 parallel agent nodes to completion, but crashed inside `app.invoke()` right at the end, with LangGraph reporting a concurrent-update conflict on the `node_timings` key.
- **Root cause:** the initial MLflow-logging design used one **shared** `node_timings: dict` field in `PipelineState`, which every one of the 4 parallel nodes (`sentiment_node`, `bias_node`, `summarize_node`, `factcheck_node`) read from and wrote back to (adding their own key to the dict each time). Since these 4 nodes run **concurrently** (the fan-out pattern from Phase 8), LangGraph's default state-channel behavior — which only permits a single write to any given key per graph "step" — saw 4 simultaneous writes to the same `node_timings` key and could not resolve which one should be applied, raising `InvalidUpdateError`.
- **Fix:** replaced the single shared dict field with **five separate, individually-named** state keys (`scrape_time_sec`, `sentiment_time_sec`, `bias_time_sec`, `summarize_time_sec`, `factcheck_time_sec`), one per node. Because each parallel node now writes to its own uniquely-named key, no two nodes ever collide on the same key in the same step — the conflict is structurally eliminated rather than worked around. `log_run_to_mlflow()` was updated to read these keys individually via a small loop over a list of key names.
- **Lesson recorded for future phases:** **any state field that will be written by more than one node running in parallel in the same LangGraph step must either (a) be split into separate per-node keys** (as done here), **or (b) be declared with an `Annotated` reducer** (e.g., `Annotated[dict, some_merge_function]`) that tells LangGraph how to combine multiple simultaneous writes into one. Simple `dict`/`list`/scalar fields default to "last value wins, error on concurrent writes" and are only safe for fields written by exactly one node (or by nodes that never run in the same step, like the sequential `scrape` → fan-out → `aggregate` structure already used for `articles`, `sentiment_results`, etc., each of which is written by exactly one node).

**Non-error observation: 0 articles scraped on one run (not a bug)**

- **Symptom:** one full pipeline run completed successfully (no crash, MLflow logged fine) but returned 0 articles from the Scraper Agent, resulting in 0 results across all 4 downstream agents for that run.
- **Cause:** most likely a transient RSS feed issue (e.g., a feed temporarily returning no items, or a brief network hiccup) at the exact moment of that particular run — the Scraper Agent itself has been reliably tested and working since Phase 3, and re-running the pipeline immediately afterward returned 5 articles normally.
- **No fix needed** — this is expected, occasional behavior when depending on live, external RSS feeds. It's a good demonstration of why the pipeline's fallback-first design (agents that gracefully handle empty input, like `FactCheckAgent` logging `"No articles provided"` rather than crashing) matters even at the orchestration level.

---

## 5. Final Working Code

### `orchestrator/orchestrator.py`

```python
import sys
import os
import time
import logging
from typing import TypedDict, List, Optional

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from langgraph.graph import StateGraph, END

from config import settings
from agents.scraper.scraper_agent import ScraperAgent
from agents.sentiment.sentiment_agent import SentimentAgent
from agents.bias.bias_agent import BiasAgent
from agents.summarizer.summarizer_agent import SummarizerAgent
from agents.factcheck.factcheck_agent import FactCheckAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class PipelineState(TypedDict, total=False):
    """
    Shared state that flows through the LangGraph graph.

    IMPORTANT: sentiment/bias/summarize/factcheck nodes run in PARALLEL
    (fan-out from scrape). LangGraph's default channel type only accepts
    ONE write per key per step - if 2+ parallel nodes write to the SAME
    key in the same step, it raises InvalidUpdateError. So instead of one
    shared "node_timings" dict (which every parallel node would try to
    write to), each node gets its OWN separate timing key below - no two
    parallel nodes ever write to the same key.
    """
    articles: List
    sentiment_results: List
    bias_results: List
    summary_results: List
    factcheck_results: List
    pipeline_complete: bool
    scrape_time_sec: float
    sentiment_time_sec: float
    bias_time_sec: float
    summarize_time_sec: float
    factcheck_time_sec: float


# ---------------------------------------------------------------------------
# NODE FUNCTIONS
# ---------------------------------------------------------------------------

def scrape_node(state: PipelineState) -> dict:
    logger.info("[NODE: scrape] Starting article scraping...")
    start = time.time()
    scraper = ScraperAgent()
    articles = scraper.scrape_all_feeds()
    duration = time.time() - start
    logger.info(f"[NODE: scrape] Done. {len(articles)} articles scraped in {duration:.1f}s")
    return {"articles": articles, "scrape_time_sec": duration}


def sentiment_node(state: PipelineState) -> dict:
    logger.info("[NODE: sentiment] Starting sentiment analysis...")
    start = time.time()
    agent = SentimentAgent()
    results = agent.analyze_batch(state["articles"])
    duration = time.time() - start
    logger.info(f"[NODE: sentiment] Done. {len(results)} results in {duration:.1f}s")
    return {"sentiment_results": results, "sentiment_time_sec": duration}


def bias_node(state: PipelineState) -> dict:
    logger.info("[NODE: bias] Starting bias detection...")
    start = time.time()
    agent = BiasAgent()
    results = agent.analyze_batch(state["articles"])
    duration = time.time() - start
    logger.info(f"[NODE: bias] Done. {len(results)} results in {duration:.1f}s")
    return {"bias_results": results, "bias_time_sec": duration}


def summarize_node(state: PipelineState) -> dict:
    logger.info("[NODE: summarize] Starting summarization...")
    start = time.time()
    agent = SummarizerAgent()
    results = agent.summarize_batch(state["articles"])
    duration = time.time() - start
    logger.info(f"[NODE: summarize] Done. {len(results)} results in {duration:.1f}s")
    return {"summary_results": results, "summarize_time_sec": duration}


def factcheck_node(state: PipelineState) -> dict:
    logger.info("[NODE: factcheck] Starting fact-check cross-verification...")
    start = time.time()
    agent = FactCheckAgent()
    results = agent.check_batch(state["articles"])
    duration = time.time() - start
    logger.info(f"[NODE: factcheck] Done. {len(results)} results in {duration:.1f}s")
    return {"factcheck_results": results, "factcheck_time_sec": duration}


def aggregate_node(state: PipelineState) -> dict:
    logger.info("[NODE: aggregate] All parallel branches complete. Summary:")
    logger.info(f"  Articles scraped:      {len(state.get('articles', []))}")
    logger.info(f"  Sentiment results:     {len(state.get('sentiment_results', []))}")
    logger.info(f"  Bias results:          {len(state.get('bias_results', []))}")
    logger.info(f"  Summary results:       {len(state.get('summary_results', []))}")
    logger.info(f"  FactCheck results:     {len(state.get('factcheck_results', []))}")
    return {"pipeline_complete": True}


# ---------------------------------------------------------------------------
# GRAPH CONSTRUCTION
# ---------------------------------------------------------------------------

def build_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("scrape", scrape_node)
    graph.add_node("sentiment", sentiment_node)
    graph.add_node("bias", bias_node)
    graph.add_node("summarize", summarize_node)
    graph.add_node("factcheck", factcheck_node)
    graph.add_node("aggregate", aggregate_node)

    graph.set_entry_point("scrape")

    graph.add_edge("scrape", "sentiment")
    graph.add_edge("scrape", "bias")
    graph.add_edge("scrape", "summarize")
    graph.add_edge("scrape", "factcheck")

    graph.add_edge("sentiment", "aggregate")
    graph.add_edge("bias", "aggregate")
    graph.add_edge("summarize", "aggregate")
    graph.add_edge("factcheck", "aggregate")

    graph.add_edge("aggregate", END)

    return graph.compile()


# ---------------------------------------------------------------------------
# MLflow helpers
#
# IMPORTANT: `import mlflow` is done LOCALLY inside this function, NOT at the
# top of the file. Reason: mlflow pulls in pandas/pyarrow/scipy, which load
# a particular native BLAS DLL into the process. If mlflow is imported BEFORE
# torch (via sentiment_agent's `from transformers import pipeline`), torch's
# own native DLL loading (torch\lib\c10.dll) silently conflicts with the
# already-loaded BLAS DLL, causing:
#   OSError: [WinError 1114] A dynamic link library (DLL) initialization
#   routine failed... Error loading "...torch\lib\c10.dll"
# Importing mlflow only AFTER all the agent modules (and therefore torch)
# have already been fully loaded avoids this conflict entirely.
# ---------------------------------------------------------------------------

def _safe_avg(values: list) -> Optional[float]:
    """Returns the average of a list of numbers, or None if the list is empty."""
    return round(sum(values) / len(values), 4) if values else None


def log_run_to_mlflow(final_state: dict, total_time: float):
    """
    Logs one MLflow run for this pipeline execution:
    - Params: model/config choices used (for comparing runs later if these change)
    - Metrics: per-node timing (read from individual state keys - see
      PipelineState note above), total time, article count, and average
      scores across sentiment/bias/factcheck results (a quick health-check
      per run).
    """
    import mlflow  # local import - see module-level note above

    mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
    mlflow.set_experiment(settings.MLFLOW_EXPERIMENT_NAME)

    with mlflow.start_run():
        mlflow.log_param("ollama_model", settings.OLLAMA_MODEL)
        mlflow.log_param("embedding_model", "all-MiniLM-L6-v2")
        mlflow.log_param("similarity_threshold", 0.35)

        # Individual per-node timing keys (replaces the old shared node_timings dict)
        timing_keys = [
            "scrape_time_sec",
            "sentiment_time_sec",
            "bias_time_sec",
            "summarize_time_sec",
            "factcheck_time_sec",
        ]
        for key in timing_keys:
            value = final_state.get(key)
            if value is not None:
                mlflow.log_metric(key, round(value, 2))

        mlflow.log_metric("total_time_sec", round(total_time, 2))

        articles = final_state.get("articles", [])
        mlflow.log_metric("articles_scraped_count", len(articles))

        sentiment_results = final_state.get("sentiment_results", [])
        bias_results = final_state.get("bias_results", [])
        factcheck_results = final_state.get("factcheck_results", [])

        avg_sentiment = _safe_avg([r.sentiment_score for r in sentiment_results])
        avg_bias = _safe_avg([r.bias_score for r in bias_results])
        avg_credibility = _safe_avg([r.credibility_score for r in factcheck_results])

        if avg_sentiment is not None:
            mlflow.log_metric("avg_sentiment_score", avg_sentiment)
        if avg_bias is not None:
            mlflow.log_metric("avg_bias_score", avg_bias)
        if avg_credibility is not None:
            mlflow.log_metric("avg_credibility_score", avg_credibility)

        logger.info("MLflow run logged successfully.")
        logger.info(f"  Tracking URI: {settings.MLFLOW_TRACKING_URI}")
        logger.info(f"  Experiment:   {settings.MLFLOW_EXPERIMENT_NAME}")


if __name__ == "__main__":
    logger.info("Building orchestrator graph...")
    app = build_graph()

    logger.info("Invoking pipeline (this will take a while - live scraping + 4 models loading)...")
    start_time = time.time()

    final_state = app.invoke({
        "articles": [],
        "sentiment_results": [],
        "bias_results": [],
        "summary_results": [],
        "factcheck_results": [],
        "pipeline_complete": False
    })

    total_time = time.time() - start_time

    print("\n--- Pipeline Complete ---")
    print(f"Total time: {total_time:.1f}s")
    print(f"Pipeline complete flag: {final_state.get('pipeline_complete')}")
    print(f"Articles scraped: {len(final_state.get('articles', []))}")
    print(f"Sentiment results: {len(final_state.get('sentiment_results', []))}")
    print(f"Bias results: {len(final_state.get('bias_results', []))}")
    print(f"Summary results: {len(final_state.get('summary_results', []))}")
    print(f"FactCheck results: {len(final_state.get('factcheck_results', []))}")

    log_run_to_mlflow(final_state, total_time)

    if final_state.get("articles"):
        first_url = final_state["articles"][0].url
        print(f"\n--- Sample: First article ({first_url}) across all agents ---")
        sentiment_match = next((r for r in final_state["sentiment_results"] if r.article_url == first_url), None)
        bias_match = next((r for r in final_state["bias_results"] if r.article_url == first_url), None)
        summary_match = next((r for r in final_state["summary_results"] if r.article_url == first_url), None)
        factcheck_match = next((r for r in final_state["factcheck_results"] if r.article_url == first_url), None)

        print(f"Sentiment: {sentiment_match}")
        print(f"Bias: {bias_match}")
        print(f"Summary: {summary_match}")
        print(f"FactCheck: {factcheck_match}")
```

**How to view logged runs (for future reference):**

```cmd
mlflow ui --backend-store-uri ./mlruns
```

Then open `http://127.0.0.1:5000` in a browser, select the `news_analyst_pipeline` experiment, and click any run to see its Parameters and Metrics.

---

## 6. Important Notes / Warnings for Future

- **Import order matters when mixing `mlflow` with `torch`/`transformers` on Windows.** If `mlflow` (or any package pulling in `pandas`/`scipy`/`pyarrow`) is imported before `torch` gets a chance to load its native DLLs, a silent DLL conflict (`OSError: [WinError 1114]`) can occur — even though every package involved is individually installed correctly. The fix used here (deferring `import mlflow` to a local import inside the one function that needs it) is a good general pattern to reach for first if this exact error resurfaces in a future phase (e.g., Docker container builds in Part C, if the base image behaves similarly).
- **Any LangGraph state field written by more than one node running in the same parallel step must use unique per-node keys (or an `Annotated` reducer).** A shared dict/list/scalar field written by multiple concurrent nodes will raise `InvalidUpdateError`. This project's convention going forward: prefer separate per-node keys (as done for the 5 timing fields) over a single shared collection, since it's simpler to reason about and avoids needing custom reducer functions.
- **A 0-article run is not necessarily a bug** — live RSS scraping can occasionally return nothing due to transient feed/network issues. The pipeline handled this gracefully end-to-end (FactCheck Agent logged a clear warning and returned an empty result list rather than crashing), and MLflow still logged a valid run for it. If 0-article runs become frequent rather than occasional, that would be worth investigating further (e.g., feed URL health, rate limiting) — but a single occurrence is expected, normal behavior.
- **`similarity_threshold` and `embedding_model` are currently hardcoded as MLflow params** (`0.35` and `"all-MiniLM-L6-v2"`) inside `log_run_to_mlflow()`, duplicating values that already live inside `FactCheckAgent.__init__()` (Phase 7). If either value is ever changed in `factcheck_agent.py`, remember to update these hardcoded values in `orchestrator.py` too, or (better, for a future refactor) have `FactCheckAgent` expose these as public attributes that `log_run_to_mlflow()` reads dynamically instead of duplicating the literals.
- **Total pipeline time varies run-to-run** (76s in Phase 8's original test, ~169-295s in this phase's runs) — largely driven by whether models (Transformers sentiment pipeline, Ollama calls, Sentence-Transformers embeddings) are "warm" (recently used, OS-level disk caching helps) versus "cold" (first use after a fresh install/reinstall, as happened here after the `torch --force-reinstall` in Step 6). This is expected and not a regression — MLflow's `total_time_sec` metric across multiple runs is exactly the kind of trend this integration is meant to help track and investigate over time.
- **The MLflow UI (`mlflow ui --backend-store-uri ./mlruns`) needs its own terminal window kept open**, similar to the FastAPI/Streamlit pattern from Part 10A — closing that terminal stops the UI server.
- **Part 10 is not yet fully complete** — this document covers only **Part B (MLflow)**. **Part C (Docker)** is still pending within Phase 10.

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
| 10B | MLflow | ✅ DONE |
| 10C | Docker | ⬅️ **NEXT** |
