# Phase 4: Agent 2 - Sentiment Analysis Agent

## Status: ✅ COMPLETE

## Concept - Simple Analogy (as explained during this phase)

Think of this agent as a **mood detector**. Give it any text and it tells you:
- **Positive** — good news, happy tone (e.g., "Company profits soared this quarter")
- **Negative** — bad news, sad/angry tone (e.g., "Massive layoffs announced")
- **Neutral** — plain factual, no strong emotion (e.g., "The meeting is scheduled for Monday")

It also gives a **confidence score** (0.0 to 1.0) — how certain it is about that label.

**Transformers (Hugging Face)** gives us a **pre-trained model** — we don't need to train anything ourselves. It's like a **ready-made expert** that has already read millions of sentences and learned to detect sentiment. We just use it directly.

## What We Did (Full Step-by-Step Walkthrough)

### Step 1 — Created the Sentiment Agent files
```bash
type nul > agents\sentiment\__init__.py
type nul > agents\sentiment\sentiment_agent.py
notepad agents\sentiment\sentiment_agent.py
```
Built a `SentimentAgent` class inside `agents/sentiment/sentiment_agent.py` with:
- `__init__()` — loads the Hugging Face `sentiment-analysis` pipeline using the `distilbert-base-uncased-finetuned-sst-2-english` model (lightweight, fast, well-suited for news-style text).
- `analyze(article)` — analyzes a single `NewsArticle`, truncating text to a safe length (2000 chars, with `max_length=512` tokens passed to the model) since transformer models have a maximum input length limit. Returns a `SentimentResult` object (label + confidence score, matching the Phase 2 schema).
- `analyze_batch(articles)` — loops through a list of articles and calls `analyze()` on each, returning a list of `SentimentResult` objects.

Design decisions explained at the time:
- Text truncation was necessary because the model can only process a limited amount of input at once — like "read one page, not the whole book."
- The model only outputs **POSITIVE** or **NEGATIVE** (binary classification) — there's no native "neutral" class. A `try/except` fallback returns `"neutral"` with score `0.0` only if the model call itself fails (not as a real third sentiment class) — this is a safety net, not a prediction.
- `try/except` wraps the model call so one problematic article doesn't crash the whole batch run.

### Step 2 — Verified syntax before running
```bash
python -m py_compile agents\sentiment\sentiment_agent.py
```
Purpose: catch typos/syntax issues before triggering a model download. Passed cleanly with no output.

### Step 3 — Ran the Sentiment Agent (first-time model download + live test)
```bash
python agents\sentiment\sentiment_agent.py
```
This was flagged in advance as a **first-run model download** step — Hugging Face downloads the `distilbert-base-uncased-finetuned-sst-2-english` model (~250MB) from the internet on first use, then caches it locally so future runs are fast and don't need to re-download.

Test used 2 hardcoded sample articles (no need to run the Scraper Agent every time just to test sentiment):
1. A positive-toned sample about record company profits.
2. A negative-toned sample about layoffs.

## Actual Output Received (from Prakash's run)

Confirmed from the screenshot shared:

```
vocab.txt: 232kB [00:00, 658kB/s]
[SentimentAgent] Model loaded successfully.
[SentimentAgent] Analyzing: Company Reports Record Profits...
[SentimentAgent] Analyzing: Massive Layoffs Announced...

==================================================
Sentiment Analysis Results
==================================================

URL: https://example.com/1
Sentiment: POSITIVE (confidence: 0.9999)
--------------------------------------------------
URL: https://example.com/2
Sentiment: NEGATIVE (confidence: 0.9993)
--------------------------------------------------

(venv) D:\project\parallel-news-analyst>
```

- Model files (`vocab.txt` and others) downloaded successfully from Hugging Face.
- Model loaded without errors.
- Both sample articles classified correctly and with very high confidence:
  - Positive-profits sample → **POSITIVE**, confidence 0.9999
  - Layoffs sample → **NEGATIVE**, confidence 0.9993
- Program completed cleanly and returned to the `(venv)` prompt — no crash, no traceback.

## Errors Faced & How We Solved Them

**No errors were faced in this phase.** The model downloaded successfully on the first attempt, loaded without issue, and both test articles were classified correctly with high confidence scores. No import errors, no download failures, no memory errors, no crashes.

This is recorded explicitly so future re-runs or comparisons can confirm Phase 4 was clean from the start — any error seen later is a new issue, not a leftover from this phase.

## Final Working Code

### `agents/sentiment/sentiment_agent.py`

```python
"""
Sentiment Agent - Analyzes sentiment (positive/negative/neutral) of news articles.
Uses Hugging Face Transformers pre-trained pipeline.
"""

import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from transformers import pipeline
from schemas.models import NewsArticle, SentimentResult


class SentimentAgent:
    """Agent responsible for analyzing sentiment of news articles."""

    def __init__(self):
        print("[SentimentAgent] Loading sentiment analysis model... (first run may take time)")
        # distilbert-base-uncased-finetuned-sst-2-english: lightweight, fast, good for news text
        self.classifier = pipeline(
            "sentiment-analysis",
            model="distilbert-base-uncased-finetuned-sst-2-english"
        )
        print("[SentimentAgent] Model loaded successfully.")

    def analyze(self, article: NewsArticle) -> SentimentResult:
        """
        Analyzes a single article's sentiment.
        Note: We truncate text to 512 tokens because most transformer models
        have a maximum input length limit.
        """
        # Truncate text - model can only handle limited length input
        text_to_analyze = article.text[:2000]  # rough character limit, model handles tokenization

        try:
            result = self.classifier(text_to_analyze, truncation=True, max_length=512)[0]

            # Model returns "POSITIVE" or "NEGATIVE" - map to our lowercase format
            label = result["label"].lower()
            score = round(result["score"], 4)

            return SentimentResult(
                article_url=article.url,
                sentiment_label=label,
                sentiment_score=score
            )
        except Exception as e:
            print(f"[SentimentAgent] Failed to analyze {article.url}: {e}")
            return SentimentResult(
                article_url=article.url,
                sentiment_label="neutral",
                sentiment_score=0.0
            )

    def analyze_batch(self, articles: list[NewsArticle]) -> list[SentimentResult]:
        """Analyzes sentiment for a list of articles."""
        results = []
        for article in articles:
            print(f"[SentimentAgent] Analyzing: {article.title[:60]}...")
            result = self.analyze(article)
            results.append(result)
        return results


if __name__ == "__main__":
    # Quick test - using sample articles (no need to run Scraper Agent every time)
    sample_articles = [
        NewsArticle(
            url="https://example.com/1",
            title="Company Reports Record Profits",
            text="The company announced record-breaking profits this quarter, exceeding all analyst expectations. Investors are thrilled with the outstanding performance and growth trajectory.",
            source="test"
        ),
        NewsArticle(
            url="https://example.com/2",
            title="Massive Layoffs Announced",
            text="The corporation announced devastating layoffs affecting thousands of employees. Workers expressed anger and frustration over the sudden and painful decision.",
            source="test"
        ),
    ]

    agent = SentimentAgent()
    results = agent.analyze_batch(sample_articles)

    print(f"\n{'='*50}")
    print("Sentiment Analysis Results")
    print(f"{'='*50}\n")

    for r in results:
        print(f"URL: {r.article_url}")
        print(f"Sentiment: {r.sentiment_label.upper()} (confidence: {r.sentiment_score})")
        print("-" * 50)
```

## Important Notes / Warnings for Future Reference

- **First run downloads the model (~250MB)** from Hugging Face — needs internet, takes 1-3 minutes depending on connection speed. After that, it's cached locally (usually under `C:\Users\<user>\.cache\huggingface`) and subsequent runs are fast.
- **Model only natively predicts POSITIVE/NEGATIVE** — there is no true "neutral" prediction from the model itself. The `"neutral"` label in our code is only a fallback used when the model call raises an exception, not a real third sentiment class.
- **Text is truncated to ~2000 characters / 512 tokens** before being sent to the model — this is required because transformer models have a fixed maximum input length. Very long articles will only have their beginning analyzed.
- **Confidence scores were very high (0.9993–0.9999)** on clearly-worded test samples — expect lower confidence on real, more nuanced news articles (mixed tone, factual-heavy text).
- Output is a list of `SentimentResult` Pydantic objects — this feeds directly into the Merger Agent (Phase 9) later, alongside outputs from Bias, Summarizer, and FactCheck agents.

## Next Phase

**Phase 5: Agent 3 - Bias Detection Agent** — Build the agent that analyzes political/editorial bias (left/right/center/neutral) in news articles.
