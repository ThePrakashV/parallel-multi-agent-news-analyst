# Phase 6 — Agent 4: Summarizer Agent

**Project:** Parallel Multi-Agent News Analyst
**Status:** ✅ DONE

---

## 1. Summary of What We Did

Built the **Summarizer Agent** (`agents/summarizer/summarizer_agent.py`), the 4th of 5 parallel agents in the pipeline. This agent takes a full news article's text and produces a `SummaryResult` (defined in `schemas/models.py`, Phase 2) containing:

- `summary` — a concise 3-4 sentence summary of the article
- `key_points` — a list of 3-5 standout facts from the article

**Approach decision:** Chose **Ollama (llama3.1)** over Transformers (`facebook/bart-large-cnn`) for this agent. Reasoning:

| Factor | Ollama (llama3.1) | Transformers (BART-large-CNN) |
|---|---|---|
| Consistency with Bias Agent | Same pattern already tested (Phase 5) | New pipeline, new dependency |
| `key_points` list output | LLM can output structured JSON with both `summary` and `key_points` in one shot | BART only summarizes — no native "key points" extraction, needs a second step |
| Model download size | Already downloaded (llama3.1 used for Bias Agent) | ~1.6GB extra download |
| Speed (CPU-only) | Slower per call, but batch-friendly | Faster raw inference |

Since `SummaryResult` needs two fields (`summary` + `key_points`), Ollama with a single structured JSON prompt was the simpler, more consistent choice — reusing the exact same "structured prompt + regex JSON extraction" pattern established in the Bias Agent (Phase 5).

### Concept — Simple Analogy

The Summarizer Agent is like a **news editor**. The editor reads a full article and reports back to the editor-in-chief in two ways:
1. "One paragraph-ல சொல்லு" → `summary` (a condensed 3-4 line version)
2. "முக்கியமான points bullet-ஆ போடு" → `key_points` (list of standout facts)

Just like the Bias Agent asked Ollama "Is this article biased?", the Summarizer Agent asks the same local LLM "Summarize this article + extract key points" — using the same JSON-structured prompting and regex-extraction safety net.

---

## 2. Full Step-by-Step Walkthrough

### Step 1 — Create the `__init__.py` file

```cmd
type nul > agents\summarizer\__init__.py
```

Empty file — just marks the `summarizer` folder as a Python package so it can be imported.

### Step 2 — Create the `summarizer_agent.py` file

```cmd
type nul > agents\summarizer\summarizer_agent.py
```

### Step 3 — Open in Notepad and paste full content

```cmd
notepad agents\summarizer\summarizer_agent.py
```

Followed the standard workflow: Notepad opened → **Ctrl+A → Delete** → pasted the full file content (see Section 3 below) → **Ctrl+S** to save → closed Notepad.

### Step 4 — Syntax check before running

Since this file has multiple methods, JSON parsing, and error handling (a "large/complex file" per working rules), ran a compile check first:

```cmd
python -m py_compile agents\summarizer\summarizer_agent.py
```

No output returned — meaning no syntax errors.

### Step 5 — Standalone test run

Made sure `ollama serve` was already running in the background, then ran the built-in test block at the bottom of the file:

```cmd
python agents\summarizer\summarizer_agent.py
```

**Actual terminal output (from screenshot):**

```
(venv) D:\project\parallel-news-analyst>python agents\summarizer\summarizer_agent.py

--- Test Result ---
URL: https://example.com/test-article
Summary: The Reserve Bank of India reduced its repo rate by 25 basis points
in an effort to support economic growth amid slowing inflation. The move was
welcomed by industry bodies and sparked a rally in bank stocks. This is the
third rate cut this year for the central bank.
Key Points: ['Repo rate lowered by 25 basis points', 'Third rate cut announced
this year', 'Bank stocks rallied after announcement']
```

Result matched expectations exactly — a clean 3-sentence summary and 3 accurate key points extracted from the sample RBI article text.

---

## 3. Final Working Code

### `agents/summarizer/__init__.py`
Empty file (no content needed).

### `agents/summarizer/summarizer_agent.py`

```python
import sys
import os
import json
import re
import logging
from typing import Optional

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import requests
from config import settings
from schemas.models import SummaryResult

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class SummarizerAgent:
    """
    Summarizer Agent - Uses Ollama (local LLM) to generate a short summary
    and a list of key points from a full news article's text.

    Pattern is intentionally similar to BiasAgent (Phase 5):
    - Structured prompt asking for JSON output
    - Regex-based extraction as a safety net (LLMs sometimes add extra text
      around the JSON even when told not to)
    """

    def __init__(self):
        self.ollama_url = f"{settings.OLLAMA_BASE_URL}/api/generate"
        self.model = settings.OLLAMA_MODEL

    def _build_prompt(self, article_text: str) -> str:
        # Truncate very long articles to keep prompt size reasonable for local LLM
        truncated_text = article_text[:4000]

        prompt = f"""You are a professional news editor. Read the article below and respond ONLY with a valid JSON object, nothing else - no explanations, no markdown formatting.

Article:
\"\"\"{truncated_text}\"\"\"

Respond in exactly this JSON format:
{{
  "summary": "A concise 3-4 sentence summary of the article",
  "key_points": ["key point 1", "key point 2", "key point 3"]
}}

Rules:
- summary must be 3-4 sentences, plain text, no bullet points inside it
- key_points must be a list of 3 to 5 short strings, each a standout fact from the article
- Do not add any text before or after the JSON object
"""
        return prompt

    def _extract_json(self, raw_response: str) -> Optional[dict]:
        """
        Ollama sometimes wraps JSON with extra text or markdown code fences.
        This pulls out the first {...} block using regex, then parses it.
        """
        match = re.search(r"\{.*\}", raw_response, re.DOTALL)
        if not match:
            return None
        json_str = match.group(0)
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            logger.warning("JSON decode failed even after regex extraction.")
            return None

    def summarize(self, article_url: str, article_text: str) -> SummaryResult:
        """
        Summarize a single article's text. Always returns a SummaryResult -
        falls back to a safe default if the LLM call or parsing fails,
        so one bad article never crashes the batch.
        """
        try:
            if not article_text or len(article_text.strip()) < 50:
                logger.warning(f"Article text too short to summarize: {article_url}")
                return SummaryResult(
                    article_url=article_url,
                    summary="Article text too short to summarize.",
                    key_points=[]
                )

            prompt = self._build_prompt(article_text)

            response = requests.post(
                self.ollama_url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=120
            )
            response.raise_for_status()

            raw_output = response.json().get("response", "")
            parsed = self._extract_json(raw_output)

            if parsed is None:
                logger.warning(f"Could not parse LLM output for {article_url}, using fallback.")
                return SummaryResult(
                    article_url=article_url,
                    summary="Summary unavailable due to parsing error.",
                    key_points=[]
                )

            summary_text = parsed.get("summary", "Summary unavailable.")
            key_points = parsed.get("key_points", [])

            if not isinstance(key_points, list):
                key_points = []

            return SummaryResult(
                article_url=article_url,
                summary=summary_text,
                key_points=key_points
            )

        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama request failed for {article_url}: {e}")
            return SummaryResult(
                article_url=article_url,
                summary="Summary unavailable - Ollama connection error.",
                key_points=[]
            )
        except Exception as e:
            logger.error(f"Unexpected error summarizing {article_url}: {e}")
            return SummaryResult(
                article_url=article_url,
                summary="Summary unavailable due to an unexpected error.",
                key_points=[]
            )

    def summarize_batch(self, articles: list) -> list[SummaryResult]:
        """
        Takes a list of NewsArticle objects (or any object with .url and .text),
        returns a list of SummaryResult.
        """
        results = []
        for article in articles:
            logger.info(f"Summarizing: {article.url}")
            result = self.summarize(article.url, article.text)
            results.append(result)
        return results


if __name__ == "__main__":
    # Quick standalone test
    agent = SummarizerAgent()

    sample_text = """
    The Reserve Bank of India on Wednesday announced a surprise cut in the repo rate,
    lowering it by 25 basis points to support economic growth amid slowing inflation.
    The move was welcomed by industry bodies, who said it would reduce borrowing costs
    for businesses and consumers alike. Bank stocks rallied following the announcement,
    with the Nifty Bank index gaining over 2 percent. Economists noted that this is the
    third rate cut this year, signaling the central bank's continued focus on boosting
    domestic demand. However, some analysts cautioned that further cuts may be limited
    if inflation picks up in the coming months.
    """

    result = agent.summarize("https://example.com/test-article", sample_text)
    print("\n--- Test Result ---")
    print(f"URL: {result.article_url}")
    print(f"Summary: {result.summary}")
    print(f"Key Points: {result.key_points}")
```

**Test/setup commands used:**

```cmd
type nul > agents\summarizer\__init__.py
type nul > agents\summarizer\summarizer_agent.py
notepad agents\summarizer\summarizer_agent.py
python -m py_compile agents\summarizer\summarizer_agent.py
python agents\summarizer\summarizer_agent.py
```

---

## 4. Errors Faced & How We Solved Them

**None.** Phase 6 ran clean on the first attempt — no syntax errors, no Ollama connection issues, no JSON parsing failures. `ollama serve` was already running in the background (as expected from prior phases), so no "Address already in use" message even appeared this time.

This continues the clean run streak from Phases 1-5 — no errors faced across the project so far.

---

## 5. Important Notes / Warnings for Future

- **Prompt pattern reused from Bias Agent (Phase 5):** structured JSON-only prompt + `re.search(r"\{.*\}", raw_response, re.DOTALL)` regex extraction + `json.loads()` inside try/except. This is now the established pattern for **any** Ollama-based agent in this project (Bias Agent, Summarizer Agent) — reuse it for future agents if another Ollama-based agent is ever needed.
- **Article text truncation:** `article_text[:4000]` — long articles are truncated to the first 4000 characters before being sent to the LLM. This keeps the prompt size reasonable for local LLM performance. If very long articles start losing important details from later in the article, this limit may need to be revisited (e.g., raised, or replaced with a smarter chunking/summarize-then-summarize approach) in a future phase.
- **Fallback-first design:** Every failure path (short text, request exception, JSON parse failure, unexpected exception) returns a valid `SummaryResult` with a safe placeholder message instead of raising — so one bad article can never crash a batch run. This matches the same defensive pattern used in Scraper, Sentiment, and Bias agents.
- **`sys.path.append(...)` placement:** As with all previous agents, this line must stay **before** the `from config import settings` and `from schemas.models import SummaryResult` imports — otherwise Python can't find `config.py`/`schemas/` from inside the `agents/summarizer/` subfolder.
- **`analyze()`/`analyze_batch()` naming inconsistency (minor, cosmetic only):** Scraper/Sentiment/Bias agents used `analyze()` / `analyze_batch()` method names; Summarizer Agent uses `summarize()` / `summarize_batch()` instead (more accurate naming for what it does). Functionally equivalent pattern — single-item + batch method — just named per-agent. Worth keeping in mind when the Orchestrator Agent (Phase 8) wires up calls to each agent, since method names differ agent-to-agent.
- **Ollama must be running:** `ollama serve` needs to be active in the background before running this agent (same requirement as Bias Agent). "Address already in use" = already running, not an error.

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
| 7 | Agent 5 - FactCheck Agent | ⬅️ **NEXT** |
| 8 | Orchestrator Agent + Parallel Execution | Pending |
| 9 | Merger Agent + FastAPI + WebSocket | Pending |
| 10 | Dashboard + MLflow + Docker | Pending |
