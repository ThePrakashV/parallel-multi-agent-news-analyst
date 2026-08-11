# Phase 5: Agent 3 - Bias Detection Agent

## Status: ✅ COMPLETE

## Concept - Simple Analogy (as explained during this phase)

Think of this agent as an **"editor's lens checker"**. The same event, written by two different newspapers, often uses different word choice, tone, and emphasis. Example:
- "Protesters clash with police" (neutral-ish framing)
- "Brave activists stand up against oppressive force" (left-leaning framing)
- "Violent mob attacks law enforcement" (right-leaning framing)

**Important honest note (as explained to Prakash at the time):**
Unlike sentiment analysis, there is **no dedicated, reliable pre-trained bias-classification model** readily available on Hugging Face with the same accuracy/maturity as sentiment models. Real production systems either fine-tune on large labeled datasets (expensive, time-consuming) or use an LLM with zero-shot prompting.

For this project, the **practical approach** chosen was: use Ollama (local LLM, already set up from previous phases) for **zero-shot classification** — essentially "asking an expert directly" rather than training a custom model. This trades guaranteed accuracy (like the sentiment model has) for flexibility and zero training cost — which is why the model's own confidence score is also captured, for transparency about how sure the classification is.

## What We Did (Full Step-by-Step Walkthrough)

### Step 1 — Created the Bias Agent files
```bash
type nul > agents\bias\__init__.py
type nul > agents\bias\bias_agent.py
notepad agents\bias\bias_agent.py
```
Built a `BiasAgent` class inside `agents/bias/bias_agent.py` with:
- `_build_prompt(article_text)` — builds a structured prompt instructing the LLM to classify bias as one of `left/right/center/neutral`, with a confidence score, and to respond in **strict JSON only** (structured prompting — keeps LLM output predictable and parseable).
- `_parse_llm_response(raw_response)` — LLMs sometimes wrap JSON in extra conversational text even when told not to (e.g., "Sure! Here's the answer: {...}"), so a **regex** (`\{.*\}`) extracts just the JSON portion before parsing. Falls back to `{"bias_label": "neutral", "bias_score": 0.0}` if parsing fails entirely.
- `analyze(article)` — sends the prompt to Ollama's `/api/generate` endpoint via `requests.post()`, with `temperature: 0.1` (low temperature = more consistent, less random output — important for classification tasks). Returns a `BiasResult` object.
- `analyze_batch(articles)` — loops through multiple articles, calling `analyze()` on each.

Design decisions explained at the time:
- `ConnectionError` is specifically caught and given a clear message ("Is 'ollama serve' running?") since this is the most likely failure point — Ollama not being started.
- A general `try/except` also wraps the whole call so any other issue (timeout, malformed response) doesn't crash the batch run — defaults to `neutral`/`0.0` instead.
- Article text is truncated to 1500 characters in the prompt to keep the LLM request reasonably sized and fast.

### Step 2 — Verified syntax before running
```bash
python -m py_compile agents\bias\bias_agent.py
```
Passed cleanly with no output.

### Step 3 — Confirmed Ollama was running
```bash
ollama serve
```

### Step 4 — Ran the Bias Agent
```bash
python agents\bias\bias_agent.py
```
Test used 1 hardcoded sample article — a neutral/factual-sounding government policy announcement — chosen specifically because it doesn't lean obviously left or right, to see how the agent handles an ambiguous case.

## Actual Output Received (from Prakash's run)

Confirmed from the screenshot shared:

```
(venv) D:\project\parallel-news-analyst>ollama serve
Error: listen tcp 127.0.0.1:11434: bind: Only one usage of each socket address (protocol/network address/port) is normally permitted.

(venv) D:\project\parallel-news-analyst>type nul > agents\bias\__init__.py

(venv) D:\project\parallel-news-analyst>type nul > agents\bias\bias_agent.py

(venv) D:\project\parallel-news-analyst>notepad agents\bias\bias_agent.py

(venv) D:\project\parallel-news-analyst>python -m py_compile agents\bias\bias_agent.py

(venv) D:\project\parallel-news-analyst>ollama serve
Error: listen tcp 127.0.0.1:11434: bind: Only one usage of each socket address (protocol/network address/port) is normally permitted.

(venv) D:\project\parallel-news-analyst>python agents\bias\bias_agent.py
[BiasAgent] Analyzing: Government Announces New Policy...

==================================================
Bias Analysis Results
==================================================

URL: https://example.com/1
Bias: CENTER (confidence: 0.5)
--------------------------------------------------

(venv) D:\project\parallel-news-analyst>
```

- `ollama serve` returned a "socket address already in use" message both times it was run — this is **not an actual error**, it simply confirms Ollama was already running in the background (from a previous session). See notes below.
- `py_compile` passed with no output — clean syntax.
- The Bias Agent successfully connected to Ollama, sent the prompt, and received a valid JSON response.
- The neutral government policy sample was classified as **CENTER** with confidence **0.5** — a reasonable, sensible result for a deliberately ambiguous/factual test article.
- Program completed cleanly, no connection errors, no JSON parse failures, no crashes.

## Errors Faced & How We Solved Them

**No real errors were faced in this phase.** The only message that appeared was the `ollama serve` "address already in use" output — which is expected behavior, not a bug, and simply means Ollama's server was already running from earlier setup. No action was needed to fix it; the Bias Agent connected and worked correctly regardless.

No connection errors, no JSON parsing failures, no crashes during the actual agent run.

## Final Working Code

### `agents/bias/bias_agent.py`

```python
"""
Bias Agent - Detects political/editorial bias (left/right/center/neutral) in news articles.
Uses Ollama (local LLM) with a structured prompt, since no reliable pre-trained
bias-classification model exists on Hugging Face like sentiment models do.
"""

import sys
import os
import json
import re

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import requests
from schemas.models import NewsArticle, BiasResult
from config import settings


class BiasAgent:
    """Agent responsible for detecting bias in news articles using a local LLM."""

    def __init__(self):
        self.ollama_url = f"{settings.OLLAMA_BASE_URL}/api/generate"
        self.model = settings.OLLAMA_MODEL

    def _build_prompt(self, article_text: str) -> str:
        """
        Builds a structured prompt asking the LLM to classify bias
        and return ONLY valid JSON - this makes parsing reliable.
        """
        return f"""You are a media bias analyst. Analyze the following news article text and classify its political/editorial bias.

Article text:
\"\"\"{article_text[:1500]}\"\"\"

Classify the bias as one of: "left", "right", "center", "neutral"
Also give a confidence score between 0.0 and 1.0.

Respond with ONLY valid JSON in this exact format, no other text:
{{"bias_label": "left", "bias_score": 0.75}}"""

    def _parse_llm_response(self, raw_response: str) -> dict:
        """
        Extracts JSON from LLM response. LLMs sometimes add extra text
        around the JSON even when asked not to, so we use regex to find it.
        """
        json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        # Fallback if parsing fails completely
        return {"bias_label": "neutral", "bias_score": 0.0}

    def analyze(self, article: NewsArticle) -> BiasResult:
        """Analyzes a single article's bias using Ollama."""
        prompt = self._build_prompt(article.text)

        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1}  # low temperature = more consistent output
                },
                timeout=60
            )
            response.raise_for_status()
            raw_output = response.json().get("response", "")

            parsed = self._parse_llm_response(raw_output)

            return BiasResult(
                article_url=article.url,
                bias_label=parsed.get("bias_label", "neutral"),
                bias_score=float(parsed.get("bias_score", 0.0))
            )
        except requests.exceptions.ConnectionError:
            print(f"[BiasAgent] ERROR: Cannot connect to Ollama. Is 'ollama serve' running?")
            return BiasResult(article_url=article.url, bias_label="neutral", bias_score=0.0)
        except Exception as e:
            print(f"[BiasAgent] Failed to analyze {article.url}: {e}")
            return BiasResult(article_url=article.url, bias_label="neutral", bias_score=0.0)

    def analyze_batch(self, articles: list[NewsArticle]) -> list[BiasResult]:
        """Analyzes bias for a list of articles."""
        results = []
        for article in articles:
            print(f"[BiasAgent] Analyzing: {article.title[:60]}...")
            result = self.analyze(article)
            results.append(result)
        return results


if __name__ == "__main__":
    sample_articles = [
        NewsArticle(
            url="https://example.com/1",
            title="Government Announces New Policy",
            text="The government today announced a new economic policy aimed at reducing inflation. Officials stated the measures would take effect next month, with mixed reactions from economists.",
            source="test"
        ),
    ]

    agent = BiasAgent()
    results = agent.analyze_batch(sample_articles)

    print(f"\n{'='*50}")
    print("Bias Analysis Results")
    print(f"{'='*50}\n")

    for r in results:
        print(f"URL: {r.article_url}")
        print(f"Bias: {r.bias_label.upper()} (confidence: {r.bias_score})")
        print("-" * 50)
```

## Important Notes / Warnings for Future Reference

- **"Address already in use" from `ollama serve` is NOT an error** — it means Ollama is already running in the background. Only run `ollama serve` if you're not sure it's running; if you see this message, it's confirmation, not a failure. Don't try to "fix" it.
- **Bias detection accuracy depends entirely on the underlying Ollama model** (`llama3.1` in this setup) — results and confidence scores will vary if the model is swapped (e.g., to `mistral`). This is expected and different from the Sentiment Agent's fixed, well-benchmarked model.
- **`temperature: 0.1` is intentional** — keeps classification output consistent across runs. If bias results start feeling too repetitive/rigid later, this can be tuned slightly higher, but for classification tasks low temperature is generally correct.
- **Confidence score of 0.5 on a neutral/ambiguous article makes sense** — it reflects genuine model uncertainty on a deliberately balanced test case, rather than a bug. Don't expect confidence near 1.0 unless the article has strong, obvious political framing.
- **The regex JSON extraction (`_parse_llm_response`) is a safety net** for LLM verbosity — if a different/larger Ollama model is used later and it starts wrapping JSON in markdown code fences (` ```json `), the regex should still work since it just looks for `{...}`, but worth re-testing if the model is changed.
- Requires Ollama to be running (`ollama serve`) before this agent will work — unlike the Sentiment Agent (Phase 4), which is fully self-contained via Transformers.

## Next Phase

**Phase 6: Agent 4 - Summarizer Agent** — Build the agent that generates concise summaries and key points from full article text.
