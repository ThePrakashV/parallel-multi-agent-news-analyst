# Phase 8 — Orchestrator Agent + Parallel Execution (LangGraph Fan-Out/Fan-In)

**Project:** Parallel Multi-Agent News Analyst
**Status:** ✅ DONE

---

## 1. Summary of What We Did

Built the **Orchestrator Agent** (`orchestrator/orchestrator.py`), which wires together all 5 individual agents built in Phases 3-7 (Scraper, Sentiment, Bias, Summarizer, FactCheck) into a single **LangGraph `StateGraph`** pipeline using a **fan-out / fan-in** pattern:

1. **`scrape`** node runs first (entry point) — produces the `articles` list.
2. **Fan-out:** `sentiment`, `bias`, `summarize`, `factcheck` nodes all depend only on `scrape`'s output, so LangGraph runs them **concurrently** rather than one after another.
3. **Fan-in:** an `aggregate` node only runs once **all 4** parallel branches have finished, and confirms/logs the final combined state.

This is the first phase that runs the **entire pipeline end-to-end** as one process — live RSS scraping through to all 4 analysis agents — rather than testing each agent standalone with mock data.

### Concept — Simple Analogy

The Orchestrator Agent is like a **newsroom editor-in-chief**. The editor first sends a reporter (Scraper) to bring back articles. Once articles are in hand, the **same batch is handed to 4 different desks at once** — Sentiment desk, Bias desk, Summarizer desk, FactCheck desk — and all 4 desks work **simultaneously**, not one after another. Once every desk reports back, the editor-in-chief collects everything in one place (fan-in) before publishing.

In LangGraph terms: a shared `PipelineState` dict flows through the graph. The `scrape` node writes to it first; then 4 independent nodes each read from it and each write their own separate results back; LangGraph automatically runs nodes with no dependency between them in parallel; the `aggregate` node is only triggered after all 4 branches complete.

---

## 2. Full Command Sequence (in exact order run)

```cmd
type nul > orchestrator\__init__.py
type nul > orchestrator\orchestrator.py
notepad orchestrator\orchestrator.py
```
→ Ctrl+A → Delete → paste first version of code → Ctrl+S → close Notepad

```cmd
pip show langgraph
```
→ (if not installed)
```cmd
pip install langgraph --prefer-binary
```

```cmd
python -m py_compile orchestrator\orchestrator.py
python orchestrator\orchestrator.py
```
→ First run crashed at the very end with `InvalidUpdateError` (see Section 4). Fixed the code, then:

```cmd
notepad orchestrator\orchestrator.py
```
→ Ctrl+A → Delete → paste **final fixed** code → Ctrl+S → close Notepad

```cmd
python -m py_compile orchestrator\orchestrator.py
python orchestrator\orchestrator.py
```
→ Final run completed the full pipeline successfully (see Section 3).

---

## 3. Full Step-by-Step Walkthrough with Actual Output

### Step 1 — Create the `__init__.py` file

```cmd
type nul > orchestrator\__init__.py
```

Empty file — marks the `orchestrator` folder as a Python package.

### Step 2 — Create the `orchestrator.py` file

```cmd
type nul > orchestrator\orchestrator.py
```

### Step 3 — Open in Notepad and paste full content (first version)

```cmd
notepad orchestrator\orchestrator.py
```

Standard workflow followed: Notepad opened → **Ctrl+A → Delete** → pasted full file content → **Ctrl+S** → closed Notepad.

### Step 4 — Confirmed `langgraph` was installed

```cmd
pip show langgraph
pip install langgraph --prefer-binary
```

### Step 5 — Syntax check

```cmd
python -m py_compile orchestrator\orchestrator.py
```

No output — no syntax errors.

### Step 6 — First full pipeline run (crashed at the aggregate node)

```cmd
python orchestrator\orchestrator.py
```

**Actual terminal output (relevant tail, first attempt):**

```
2026-08-08 22:22:54,807 - INFO -   FactCheck results:     5
Traceback (most recent call last):
  File "D:\project\parallel-news-analyst\orchestrator\orchestrator.py", line 145, in <module>
    final_state = app.invoke({
                  ^^^^^^^^^^^^
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\pregel\__init__.py", line 1586, in invoke
    for chunk in self.stream(
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\pregel\__init__.py", line 1315, in stream
    for _ in runner.tick(
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\pregel\runner.py", line 56, in tick
    run_with_retry(t, retry_policy)
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\pregel\retry.py", line 29, in run_with_retry
    task.proc.invoke(task.input, config)
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\utils\runnable.py", line 412, in invoke
    input = context.run(step.invoke, input, config)
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\utils\runnable.py", line 176, in invoke
    ret = context.run(self.func, input, **kwargs)
          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\pregel\write.py", line 85, in _write
    self.do_write(
  File "D:\project\parallel-news-analyst\venv\Lib\site-packages\langgraph\pregel\write.py", line 138, in do_write
    raise InvalidUpdateError(
langgraph.errors.InvalidUpdateError: Must write to at least one of ['articles', 'sentiment_results', 'bias_results', 'summary_results', 'factcheck_results']

(venv) D:\project\parallel-news-analyst>
```

**Important:** scraping and all 4 parallel agent nodes (sentiment, bias, summarize, factcheck) had already completed successfully before this crash — logs confirmed `FactCheck results: 5` right before the traceback. The failure was isolated entirely to the final `aggregate` node.

### Step 7 — Diagnosed and fixed the `InvalidUpdateError`

**Root cause:** `aggregate_node` returned an empty dict `{}`. LangGraph requires every node to write an update to **at least one** declared state key on every invocation — returning `{}` is treated as an invalid/no-op write and raises `InvalidUpdateError`, even though the node's logic (logging a summary) had already run correctly.

**Fix applied:**
- Added a new state field `pipeline_complete: bool` to the `PipelineState` TypedDict.
- Changed `aggregate_node`'s return statement from `return {}` to `return {"pipeline_complete": True}` — now it writes a real state update.
- Updated the initial state dict passed to `app.invoke({...})` to include `"pipeline_complete": False`.
- Added a print line in the `__main__` block to show the final `pipeline_complete` flag value for visibility.

### Step 8 — Re-opened in Notepad with the fix

```cmd
notepad orchestrator\orchestrator.py
```

Ctrl+A → Delete → pasted the full updated code (with `pipeline_complete` field) → Ctrl+S → closed Notepad.

### Step 9 — Syntax check again

```cmd
python -m py_compile orchestrator\orchestrator.py
```

No output — no syntax errors.

### Step 10 — Re-ran the full pipeline (success)

```cmd
python orchestrator\orchestrator.py
```

**Actual terminal output (relevant tail, fixed version):**

```
2026-08-08 22:25:43,006 - INFO - [NODE: factcheck] Done. 5 results in 4.2s
2026-08-08 22:25:52,798 - INFO - Summarizing: https://www.bbc.co.uk/news/articles/cy9wy3y0e5wo?at_medium=RSS&at_campaign=rss
[BiasAgent] Analyzing: US offers $1bn to Colombia on new right-wing president's fir...
2026-08-08 22:26:06,661 - INFO - Summarizing: https://www.bbc.co.uk/sport/football/articles/c70gn3w5ek5o?at_medium=RSS&at_campaign=rss
[BiasAgent] Analyzing: Jorge Messi: Lionel Messi's father dies aged 68 after long i...
2026-08-08 22:26:21,230 - INFO - Summarizing: https://www.bbc.co.uk/news/articles/c5yv5l6yr5ko?at_medium=RSS&at_campaign=rss
[BiasAgent] Analyzing: Spain to impose border controls against Italy as row over Ce...
2026-08-08 22:26:35,213 - INFO - Summarizing: https://www.bbc.co.uk/news/articles/cewr8wel4z8o?at_medium=RSS&at_campaign=rss
[BiasAgent] Analyzing: Madonna pays tribute to 'genius, otherworldly' producer Will...
2026-08-08 22:26:46,926 - INFO - [NODE: summarize] Done. 5 results in 68.1s
2026-08-08 22:26:48,734 - INFO - [NODE: bias] Done. 5 results in 69.9s
2026-08-08 22:26:48,735 - INFO - [NODE: aggregate] All parallel branches complete. Summary:
2026-08-08 22:26:48,736 - INFO -   Articles scraped:      5
2026-08-08 22:26:48,736 - INFO -   Sentiment results:     5
2026-08-08 22:26:48,736 - INFO -   Bias results:          5
2026-08-08 22:26:48,736 - INFO -   Summary results:       5
2026-08-08 22:26:48,736 - INFO -   FactCheck results:     5

--- Pipeline Complete ---
Total time: 75.8s
Pipeline complete flag: True
Articles scraped: 5
Sentiment results: 5
Bias results: 5
Summary results: 5
FactCheck results: 5

--- Sample: First article (https://www.bbc.co.uk/news/articles/cewr898jy8go?at_medium=RSS&at_campaign=rss) across all agents ---
Sentiment: article_url='https://www.bbc.co.uk/news/articles/cewr898jy8go?at_medium=RSS&at_campaign=rss' sentiment_label='negative' sentiment_score=0.984
Bias: article_url='https://www.bbc.co.uk/news/articles/cewr898jy8go?at_medium=RSS&at_campaign=rss' bias_label='center' bias_score=0.65
Summary: article_url='https://www.bbc.co.uk/news/articles/cewr898jy8go?at_medium=RSS&at_campaign=rss' summary="US President Donald Trump's former personal lawyer Todd Blanche has been confirmed as attorney general in a 50-49 vote. The confirmation brings an end to a lengthy standoff between Senate Republicans and the Trump administration. Blanche won the vote despite concerns raised by some Republican senators about his handling of certain documents and funds." key_points=['Todd Blanche was confirmed as attorney general in a narrow 50-49 vote', 'Blanche had served as acting attorney general since April', 'Two Republican senators, Collins and Murkowski, opposed his nomination']
FactCheck: article_url='https://www.bbc.co.uk/news/articles/cewr898jy8go?at_medium=RSS&at_campaign=rss' similar_articles_found=0 credibility_score=0.0 similar_sources=[]

(venv) D:\project\parallel-news-analyst>
```

**Parallel execution confirmed:** the `summarize` node (68.1s) and `bias` node (69.9s) both finished within ~2 seconds of each other (22:26:46 vs 22:26:48), even though each individually takes over a minute. If they had run sequentially, the combined time would have been ~138s — instead the whole pipeline (scrape + all 4 agents + aggregate) completed in **75.8s total**, confirming the fan-out actually ran the 4 agent nodes concurrently rather than one after another.

Live RSS scraping returned 5 real BBC articles covering different topics (Trump/Todd Blanche, Colombia aid, Messi's father, Spain-Italy border row, Madonna tribute) — each agent processed all 5 correctly. The sample first-article walkthrough shows all 4 agents' outputs correctly matched to the same `article_url`.

---

## 4. Errors Faced & How We Solved Them

**Error: `langgraph.errors.InvalidUpdateError: Must write to at least one of [...]` at the `aggregate` node**

- **Symptom:** Full traceback through LangGraph's internal `pregel` execution engine (`invoke` → `stream` → `runner.tick` → `run_with_retry` → `_write` → `do_write`), ending in `InvalidUpdateError`. Crucially, this happened **after** scraping and all 4 parallel agent nodes had already completed successfully (`FactCheck results: 5` logged right before the crash) — so the fan-out/fan-in graph structure itself was correct; only the final `aggregate` node's return value was the problem.
- **Root cause:** `aggregate_node` was written to just log a summary and `return {}` (an empty dict), since it wasn't meant to transform any data yet (that's planned for the Merger Agent in Phase 9). However, LangGraph enforces that every node must write an update to **at least one** of the declared `PipelineState` keys on each invocation — an empty dict is treated as an invalid write, not a valid "no-op."
- **Fix:**
  1. Added a new boolean field `pipeline_complete` to the `PipelineState` TypedDict.
  2. Changed `aggregate_node` to `return {"pipeline_complete": True}` instead of `return {}`.
  3. Updated the initial state passed into `app.invoke({...})` to include `"pipeline_complete": False`, keeping the initial state shape consistent with the full `PipelineState` schema.
- **Result after fix:** pipeline ran end-to-end without errors, `pipeline_complete: True` printed correctly in the final summary.

---

## 5. Final Working Code

### `orchestrator/__init__.py`
Empty file (no content needed).

### `orchestrator/orchestrator.py`

```python
import sys
import os
import time
import logging
from typing import TypedDict, List, Optional

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from langgraph.graph import StateGraph, END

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
    Each node reads what it needs from this dict and returns a partial
    update (LangGraph merges the returned dict into the overall state).
    """
    articles: List
    sentiment_results: List
    bias_results: List
    summary_results: List
    factcheck_results: List
    pipeline_complete: bool


# ---------------------------------------------------------------------------
# NODE FUNCTIONS
# Each node is a plain function: (state) -> partial state update (dict)
# ---------------------------------------------------------------------------

def scrape_node(state: PipelineState) -> dict:
    logger.info("[NODE: scrape] Starting article scraping...")
    start = time.time()
    scraper = ScraperAgent()
    articles = scraper.scrape_all_feeds()
    logger.info(f"[NODE: scrape] Done. {len(articles)} articles scraped in {time.time() - start:.1f}s")
    return {"articles": articles}


def sentiment_node(state: PipelineState) -> dict:
    logger.info("[NODE: sentiment] Starting sentiment analysis...")
    start = time.time()
    agent = SentimentAgent()
    results = agent.analyze_batch(state["articles"])
    logger.info(f"[NODE: sentiment] Done. {len(results)} results in {time.time() - start:.1f}s")
    return {"sentiment_results": results}


def bias_node(state: PipelineState) -> dict:
    logger.info("[NODE: bias] Starting bias detection...")
    start = time.time()
    agent = BiasAgent()
    results = agent.analyze_batch(state["articles"])
    logger.info(f"[NODE: bias] Done. {len(results)} results in {time.time() - start:.1f}s")
    return {"bias_results": results}


def summarize_node(state: PipelineState) -> dict:
    logger.info("[NODE: summarize] Starting summarization...")
    start = time.time()
    agent = SummarizerAgent()
    results = agent.summarize_batch(state["articles"])
    logger.info(f"[NODE: summarize] Done. {len(results)} results in {time.time() - start:.1f}s")
    return {"summary_results": results}


def factcheck_node(state: PipelineState) -> dict:
    logger.info("[NODE: factcheck] Starting fact-check cross-verification...")
    start = time.time()
    agent = FactCheckAgent()
    results = agent.check_batch(state["articles"])
    logger.info(f"[NODE: factcheck] Done. {len(results)} results in {time.time() - start:.1f}s")
    return {"factcheck_results": results}


def aggregate_node(state: PipelineState) -> dict:
    """
    Fan-in node. By the time LangGraph reaches this node, all 4 parallel
    branches (sentiment, bias, summarize, factcheck) have already completed
    and their results are merged into the shared state.
    This node doesn't transform anything yet (Merger Agent in Phase 9 will
    do the real combining into a FinalReport) - here we just confirm
    everything arrived correctly.

    IMPORTANT: LangGraph requires every node to write to at least one state
    key - returning {} raises InvalidUpdateError. So we set a real flag
    (pipeline_complete) here instead of returning an empty dict.
    """
    logger.info("[NODE: aggregate] All parallel branches complete. Summary:")
    logger.info(f"  Articles scraped:      {len(state.get('articles', []))}")
    logger.info(f"  Sentiment results:     {len(state.get('sentiment_results', []))}")
    logger.info(f"  Bias results:          {len(state.get('bias_results', []))}")
    logger.info(f"  Summary results:       {len(state.get('summary_results', []))}")
    logger.info(f"  FactCheck results:     {len(state.get('factcheck_results', []))}")
    return {"pipeline_complete": True}


# ---------------------------------------------------------------------------
# GRAPH CONSTRUCTION
# Fan-out: scrape -> (sentiment, bias, summarize, factcheck) run in parallel
# Fan-in:  all 4 -> aggregate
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

    # Fan-out: scrape feeds into all 4 agent nodes at the same graph "level".
    # LangGraph runs nodes with no dependency between them concurrently.
    graph.add_edge("scrape", "sentiment")
    graph.add_edge("scrape", "bias")
    graph.add_edge("scrape", "summarize")
    graph.add_edge("scrape", "factcheck")

    # Fan-in: aggregate only runs once ALL 4 parallel branches have finished.
    graph.add_edge("sentiment", "aggregate")
    graph.add_edge("bias", "aggregate")
    graph.add_edge("summarize", "aggregate")
    graph.add_edge("factcheck", "aggregate")

    graph.add_edge("aggregate", END)

    return graph.compile()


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

---

## 6. Important Notes / Warnings for Future

- **Every LangGraph node MUST return a non-empty dict update.** Returning `{}` raises `InvalidUpdateError`, even for "pass-through" or "just logging" nodes. If a future node genuinely has nothing new to contribute, add a dedicated flag field (like `pipeline_complete` here) rather than returning nothing.
- **Fan-out/fan-in confirmed working via real timing data**, not just by trusting LangGraph's docs: `summarize` (68.1s) and `bias` (69.9s) nodes finished within ~2 seconds of each other despite each taking over a minute individually — proof they ran concurrently. Total pipeline time (75.8s) was far less than the sum of all 4 agents run one-by-one would have been. Useful reference point: if a future pipeline run's total time starts looking close to the *sum* of individual node times instead of the *max*, that's a sign parallel execution has broken (e.g., accidental added edge creating a false dependency).
- **First full pipeline run is slow** (~75-80s observed) because it does live RSS scraping (network-dependent) AND loads 4 separate models from scratch (Transformers sentiment pipeline, Ollama bias + summarizer calls, Sentence-Transformers embedding model) with no caching/reuse between runs. This is expected at this phase; Phase 9/10 (FastAPI + Docker) may look at keeping models warm/loaded if latency needs improving later.
- **Different agents log differently** — noticed in the actual output that `BiasAgent` uses `print`-style `[BiasAgent] Analyzing: ...` lines (from Phase 5) while other agents use the standard `logging` module format (`2026-... - INFO - ...`). This is cosmetic only and doesn't affect functionality, but worth remembering if trying to grep/filter logs later — the Bias Agent's print statements won't match the same log-parsing pattern as the others.
- **Live scraping means results are non-deterministic across runs** — this run happened to scrape 5 real BBC articles about Trump's AG confirmation, Colombia aid, Messi's father, Spain-Italy border row, and Madonna. A future run will very likely fetch different live headlines. This is expected and fine for this phase (correctness of pipeline, not reproducibility of content).
- **`state["articles"]` is read directly (no `.get()` with default) inside `sentiment_node`, `bias_node`, `summarize_node`, `factcheck_node`.** This works because `scrape_node` always runs first (entry point) and always writes `articles` (even if the list happens to be empty, the key still exists). If the graph structure is ever changed such that one of these nodes could run before `scrape_node`, this would need to change to a safer `.get("articles", [])`.
- **Method-name differences across agents (noted since Phase 7) mattered here:** the orchestrator had to call `scrape_all_feeds()`, `analyze_batch()` (used by both Sentiment and Bias), `summarize_batch()`, and `check_batch()` — four different method names for the same "process a batch of articles" concept. Now that Phase 8 is done, this inconsistency is "baked into" the codebase; worth keeping in mind for Phase 9 (Merger Agent) since it will also need to call into result lists shaped slightly differently by each agent's `FooResult` model.
- **`ollama serve` must be running in the background before running the orchestrator** — both BiasAgent and SummarizerAgent depend on it internally; if it's not running, those two branches will fail/return fallback results while Sentiment/FactCheck (which don't use Ollama) would still succeed, producing a partial/inconsistent-looking pipeline result.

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
| 9 | Merger Agent + FastAPI + WebSocket | ⬅️ **NEXT** |
| 10 | Dashboard (Plotly) + MLflow + Docker | Pending |
