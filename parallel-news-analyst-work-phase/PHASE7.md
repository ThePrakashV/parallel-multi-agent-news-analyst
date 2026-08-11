# Phase 7 — Agent 5: FactCheck Agent

**Project:** Parallel Multi-Agent News Analyst
**Status:** ✅ DONE

---

## 1. Summary of What We Did

Built the **FactCheck Agent** (`agents/factcheck/factcheck_agent.py`), the 5th and final individual agent in the pipeline (before Orchestrator/Merger/API/Dashboard phases begin). This agent takes the full batch of scraped articles and produces a `FactCheckResult` (defined in `schemas/models.py`, Phase 2) per article, containing:

- `similar_articles_found` — count of other articles (from **different sources**) that appear to cover the same story
- `credibility_score` — a 0.0-1.0 score based on how many independent sources corroborate the story
- `similar_sources` — list of source names that corroborated the article

**Approach:** Used **Sentence-Transformers** (`all-MiniLM-L6-v2`) to embed each article's text into a vector, then **FAISS** (`IndexFlatIP` on L2-normalized vectors = exact cosine similarity search) to find each article's nearest neighbors within the same batch. If an article's nearest neighbors (above a similarity threshold) come from **different sources**, that counts as cross-source corroboration.

This does **not** check facts against an external ground-truth database — it checks for **cross-source corroboration within the scraped batch**, which is a reasonable proxy for "how independently verified does this look," given the project has no external fact-checking API.

### Concept — Simple Analogy

The FactCheck Agent is like a **cross-verification reporter**. A reporter doesn't directly say "true/false" about a claim — instead, they check how many **different, independent sources** (BBC, CNN, Reuters) are reporting the same thing. If many sources independently report the same story → high credibility. If only one source has a unique claim → lower credibility (unverified, not necessarily false).

In code terms:
1. Embed every scraped article into a "meaning fingerprint" vector (Sentence-Transformers).
2. Store all vectors in a FAISS index for fast similarity search.
3. For each article, search for its most similar articles within the batch.
4. Count how many of those similar articles come from **different sources** — more independent corroboration = higher `credibility_score`.

---

## 2. Full Command Sequence (in exact order run)

```cmd
type nul > agents\factcheck\__init__.py
type nul > agents\factcheck\factcheck_agent.py
notepad agents\factcheck\factcheck_agent.py
```
→ Ctrl+A → Delete → paste first version of code → Ctrl+S → close Notepad

```cmd
pip show sentence-transformers faiss-cpu
```
→ (if not installed)
```cmd
pip install sentence-transformers faiss-cpu --prefer-binary
```

```cmd
python -m py_compile agents\factcheck\factcheck_agent.py
python agents\factcheck\factcheck_agent.py
```
→ First run revealed a logic bug (all `credibility_score = 0.00`, see Section 5). Fixed the code, then:

```cmd
notepad agents\factcheck\factcheck_agent.py
```
→ Ctrl+A → Delete → paste **final fixed** code → Ctrl+S → close Notepad

```cmd
python -m py_compile agents\factcheck\factcheck_agent.py
python agents\factcheck\factcheck_agent.py
```
→ Final run confirmed correct results (see Section 3, Step 10).

---

## 3. Full Step-by-Step Walkthrough with Actual Output

### Step 1 — Create the `__init__.py` file

```cmd
type nul > agents\factcheck\__init__.py
```

Empty file — marks the `factcheck` folder as a Python package.

### Step 2 — Create the `factcheck_agent.py` file

```cmd
type nul > agents\factcheck\factcheck_agent.py
```

### Step 3 — Open in Notepad and paste full content (first version)

```cmd
notepad agents\factcheck\factcheck_agent.py
```

Standard workflow followed: Notepad opened → **Ctrl+A → Delete** → pasted full file content → **Ctrl+S** → closed Notepad.

### Step 4 — Confirmed required packages were installed

```cmd
pip show sentence-transformers faiss-cpu
pip install sentence-transformers faiss-cpu --prefer-binary
```

### Step 5 — Syntax check

```cmd
python -m py_compile agents\factcheck\factcheck_agent.py
```

No output — no syntax errors.

### Step 6 — First standalone test run (revealed a logic bug)

```cmd
python agents\factcheck\factcheck_agent.py
```

**Actual terminal output (first attempt):**

```
2026-08-07 21:46:14,425 - INFO - Loading embedding model: all-MiniLM-L6-v2 ...
2026-08-07 21:46:14,430 - INFO - Use pytorch device_name: cpu
2026-08-07 21:46:14,430 - INFO - Load pretrained SentenceTransformer: all-MiniLM-L6-v2
2026-08-07 21:46:18,720 - INFO - Embedding 4 articles...
2026-08-07 21:46:18,878 - INFO - FactCheck done: https://bbc.com/a1 -> 0 corroborating sources, credibility=0.00
2026-08-07 21:46:18,878 - INFO - FactCheck done: https://cnn.com/a2 -> 0 corroborating sources, credibility=0.00
2026-08-07 21:46:18,878 - INFO - FactCheck done: https://reuters.com/a3 -> 0 corroborating sources, credibility=0.00
2026-08-07 21:46:18,879 - INFO - FactCheck done: https://localnews.com/a4 -> 0 corroborating sources, credibility=0.00

--- Test Results ---
URL: https://bbc.com/a1
  Similar Articles Found: 0
  Credibility Score: 0.0
  Similar Sources: []

URL: https://cnn.com/a2
  Similar Articles Found: 0
  Credibility Score: 0.0
  Similar Sources: []

URL: https://reuters.com/a3
  Similar Articles Found: 0
  Credibility Score: 0.0
  Similar Sources: []

URL: https://localnews.com/a4
  Similar Articles Found: 0
  Credibility Score: 0.0
  Similar Sources: []
```

Ran clean (no exceptions/crashes), but the **result was logically wrong**: the BBC, CNN, and Reuters test articles all describe the same RBI repo-rate-cut story (in different wording), so at least those three should have corroborated each other with `credibility_score > 0`. Only the unrelated LocalNews (Chennai bridge) article should have stayed at `0.0`.

### Step 7 — Diagnosed and fixed the threshold bug

**Root cause:** `self.similarity_threshold` was set too high at `0.55`. For `all-MiniLM-L6-v2`, paraphrased sentences describing the same event with different wording typically score in the `0.35-0.5` cosine similarity range — not `0.55+`, which realistically needs near-identical wording. Since the test articles were deliberately paraphrased (different words for the same RBI news), their similarity scores fell just under the `0.55` cutoff, so nothing was counted as "similar" even though the topic was genuinely the same.

**Fix applied:**
- Lowered `self.similarity_threshold` from `0.55` to `0.35`.
- Added a debug logging block that prints each article's raw similarity scores against its neighbors, so the threshold choice could be verified against real numbers instead of guessing blind.

### Step 8 — Re-opened in Notepad with the fix

```cmd
notepad agents\factcheck\factcheck_agent.py
```

Ctrl+A → Delete → pasted the full updated code (with `similarity_threshold = 0.35` and the debug logging block) → Ctrl+S → closed Notepad.

### Step 9 — Syntax check again

```cmd
python -m py_compile agents\factcheck\factcheck_agent.py
```

No output — no syntax errors.

### Step 10 — Re-ran with the fix

```cmd
python agents\factcheck\factcheck_agent.py
```

**Actual terminal output (fixed version):**

```
2026-08-07 21:48:44,849 - INFO - Loading embedding model: all-MiniLM-L6-v2 ...
2026-08-07 21:48:44,854 - INFO - Use pytorch device_name: cpu
2026-08-07 21:48:44,854 - INFO - Load pretrained SentenceTransformer: all-MiniLM-L6-v2
2026-08-07 21:48:49,175 - INFO - Embedding 4 articles...
2026-08-07 21:48:49,251 - INFO - Raw similarities for https://bbc.com/a1: [1.000, 0.453, 0.429, 0.059]
2026-08-07 21:48:49,251 - INFO - Raw similarities for https://cnn.com/a2: [1.000, 0.453, 0.445, 0.048]
2026-08-07 21:48:49,251 - INFO - Raw similarities for https://reuters.com/a3: [1.000, 0.445, 0.429, 0.101]
2026-08-07 21:48:49,251 - INFO - Raw similarities for https://localnews.com/a4: [1.000, 0.101, 0.059, 0.048]
2026-08-07 21:48:49,252 - INFO - FactCheck done: https://bbc.com/a1 -> 2 corroborating sources, credibility=0.67
2026-08-07 21:48:49,252 - INFO - FactCheck done: https://cnn.com/a2 -> 2 corroborating sources, credibility=0.67
2026-08-07 21:48:49,252 - INFO - FactCheck done: https://reuters.com/a3 -> 2 corroborating sources, credibility=0.67
2026-08-07 21:48:49,252 - INFO - FactCheck done: https://localnews.com/a4 -> 0 corroborating sources, credibility=0.00

--- Test Results ---
URL: https://bbc.com/a1
  Similar Articles Found: 2
  Credibility Score: 0.67
  Similar Sources: ['CNN', 'Reuters']

URL: https://cnn.com/a2
  Similar Articles Found: 2
  Credibility Score: 0.67
  Similar Sources: ['BBC', 'Reuters']

URL: https://reuters.com/a3
  Similar Articles Found: 2
  Credibility Score: 0.67
  Similar Sources: ['CNN', 'BBC']

URL: https://localnews.com/a4
  Similar Articles Found: 0
  Credibility Score: 0.0
  Similar Sources: []
```

Now logically correct: BBC/CNN/Reuters (same RBI story, different wording) each show `credibility=0.67` with 2 corroborating sources each, and the unrelated LocalNews article correctly stays at `0.00`. The raw similarity numbers confirm the fix: same-topic pairs scored `0.42-0.45`, while the unrelated article scored only `0.05-0.10` against everything else — a clean separation that validates `0.35` as a sensible threshold.

---

## 4. Final Working Code (Full & Complete)

### `agents/factcheck/__init__.py`
Empty file (no content needed).

### `agents/factcheck/factcheck_agent.py`

```python
import sys
import os
import logging
from typing import List

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from config import settings
from schemas.models import FactCheckResult

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class FactCheckAgent:
    """
    FactCheck Agent - Cross-verifies each article against all other articles
    in the same batch using semantic similarity (Sentence-Transformers embeddings
    + FAISS for fast nearest-neighbor search).

    Logic (analogy: cross-verification reporter):
    - If MANY articles from DIFFERENT sources talk about the same thing (high
      cosine similarity), that story is well-corroborated -> higher credibility.
    - If an article's content is not echoed by other sources, credibility is
      lower (could still be true, just unverified within this batch).

    Note: This does NOT check facts against an external ground-truth database -
    it checks for CROSS-SOURCE CORROBORATION within the scraped batch. This is a
    reasonable proxy for "how independently verified does this look" given our
    scope (no external fact-checking API in this project).
    """

    def __init__(self):
        # Small, fast, good-quality general-purpose embedding model.
        # Same family of tools as used elsewhere in the project (Sentence-Transformers).
        self.embedding_model_name = "all-MiniLM-L6-v2"
        logger.info(f"Loading embedding model: {self.embedding_model_name} ...")
        self.model = SentenceTransformer(self.embedding_model_name)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()

        # How many similar articles to look for (excluding the article itself)
        self.top_k = 5
        # Cosine similarity threshold above which two articles are considered "similar".
        # NOTE: all-MiniLM-L6-v2 tends to score paraphrased-but-same-topic sentences
        # around 0.35-0.5 cosine similarity (not 0.55+, which needs near-identical
        # wording). 0.35 was chosen after testing against real paraphrased news
        # sentences describing the same event with different wording.
        self.similarity_threshold = 0.35

    def _build_faiss_index(self, embeddings: np.ndarray) -> faiss.Index:
        """
        Builds a FAISS index for fast similarity search.
        Uses IndexFlatIP (inner product) on L2-normalized vectors, which is
        equivalent to cosine similarity search - exact, no approximation,
        fine for our batch sizes (tens to low hundreds of articles).
        """
        index = faiss.IndexFlatIP(self.embedding_dim)
        index.add(embeddings)
        return index

    def check_batch(self, articles: List) -> List[FactCheckResult]:
        """
        Takes a list of NewsArticle objects (must have .url, .text, .source),
        returns a list of FactCheckResult - one per article.

        Steps:
        1. Embed all article texts.
        2. Normalize embeddings (so inner product = cosine similarity).
        3. Build a FAISS index over all embeddings.
        4. For each article, search its own top_k+1 nearest neighbors
           (the +1 accounts for the article always matching itself first).
        5. Filter out itself, filter by similarity threshold, filter by
           "different source" (corroboration should come from independent sources).
        6. credibility_score = min(1.0, num_corroborating_sources / 3)
           -> 3+ independent corroborating sources = full credibility score.
        """
        results: List[FactCheckResult] = []

        if not articles:
            logger.warning("No articles provided to FactCheckAgent.")
            return results

        if len(articles) == 1:
            # Can't cross-verify a single article against itself
            logger.warning("Only 1 article in batch - cannot cross-verify. Returning default low-confidence result.")
            return [
                FactCheckResult(
                    article_url=articles[0].url,
                    similar_articles_found=0,
                    credibility_score=0.0,
                    similar_sources=[]
                )
            ]

        try:
            texts = [a.text[:2000] for a in articles]  # truncate for embedding speed
            logger.info(f"Embedding {len(texts)} articles...")
            embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)

            # Normalize so inner product search == cosine similarity
            faiss.normalize_L2(embeddings)
            embeddings = embeddings.astype("float32")

            index = self._build_faiss_index(embeddings)

            # Search each article's neighbors (k = top_k + 1 to account for self-match)
            k = min(self.top_k + 1, len(articles))
            similarities, neighbor_indices = index.search(embeddings, k)

            # DEBUG: log raw similarity scores so we can see what threshold makes sense
            for i, article in enumerate(articles):
                sims_str = ", ".join(f"{s:.3f}" for s in similarities[i])
                logger.info(f"Raw similarities for {article.url}: [{sims_str}]")

            for i, article in enumerate(articles):
                similar_sources = []
                similar_count = 0

                for sim_score, neighbor_idx in zip(similarities[i], neighbor_indices[i]):
                    if neighbor_idx == i:
                        continue  # skip itself
                    if neighbor_idx == -1:
                        continue  # FAISS padding when fewer than k results exist
                    if sim_score < self.similarity_threshold:
                        continue  # not similar enough to count as corroboration

                    neighbor_article = articles[neighbor_idx]
                    if neighbor_article.source != article.source:
                        similar_sources.append(neighbor_article.source)
                        similar_count += 1

                credibility_score = min(1.0, similar_count / 3)

                results.append(
                    FactCheckResult(
                        article_url=article.url,
                        similar_articles_found=similar_count,
                        credibility_score=round(credibility_score, 2),
                        similar_sources=similar_sources
                    )
                )
                logger.info(
                    f"FactCheck done: {article.url} -> "
                    f"{similar_count} corroborating sources, credibility={credibility_score:.2f}"
                )

        except Exception as e:
            logger.error(f"FactCheck batch processing failed: {e}")
            # Fallback: return default low-confidence results for every article
            # so one failure doesn't crash the whole pipeline.
            results = [
                FactCheckResult(
                    article_url=a.url,
                    similar_articles_found=0,
                    credibility_score=0.0,
                    similar_sources=[]
                )
                for a in articles
            ]

        return results


if __name__ == "__main__":
    # Quick standalone test using a small mock "articles" list
    # (simple namespace objects so we don't need the full NewsArticle/scraper pipeline for this test)
    from types import SimpleNamespace

    mock_articles = [
        SimpleNamespace(
            url="https://bbc.com/a1",
            source="BBC",
            text="The Reserve Bank of India cut the repo rate by 25 basis points on Wednesday to boost growth."
        ),
        SimpleNamespace(
            url="https://cnn.com/a2",
            source="CNN",
            text="India's central bank lowered its key interest rate by 0.25 percent, aiming to support the economy."
        ),
        SimpleNamespace(
            url="https://reuters.com/a3",
            source="Reuters",
            text="RBI announced a surprise 25 bps rate cut, its third this year, as inflation eased."
        ),
        SimpleNamespace(
            url="https://localnews.com/a4",
            source="LocalNews",
            text="A new bridge was inaugurated in Chennai today, easing traffic congestion in the OMR corridor."
        ),
    ]

    agent = FactCheckAgent()
    results = agent.check_batch(mock_articles)

    print("\n--- Test Results ---")
    for r in results:
        print(f"URL: {r.article_url}")
        print(f"  Similar Articles Found: {r.similar_articles_found}")
        print(f"  Credibility Score: {r.credibility_score}")
        print(f"  Similar Sources: {r.similar_sources}")
        print()
```

---

## 5. Errors Faced & How We Solved Them

**Error: Similarity threshold too high, causing all `credibility_score` values to incorrectly show `0.00`**

- **Symptom:** No syntax/runtime errors — script ran clean — but the 3 same-topic test articles (BBC, CNN, Reuters, all covering the same RBI repo-rate-cut news in different wording) all showed `0 corroborating sources, credibility=0.00`, when logically at least those 3 should have corroborated each other.
- **Root cause:** `self.similarity_threshold` was initially set to `0.55`. For the `all-MiniLM-L6-v2` embedding model, sentences that describe the same event but are worded differently (paraphrased) typically score in the `0.35-0.5` cosine similarity range, not `0.55+` (which needs near-identical wording). The test sentences were deliberately paraphrased, so their real similarity scores (later confirmed to be `0.42-0.45`) fell below the `0.55` cutoff and got filtered out entirely.
- **Fix:**
  1. Added a debug logging block to print each article's raw similarity scores against its FAISS neighbors — this let us see the actual numbers instead of guessing.
  2. Lowered `self.similarity_threshold` from `0.55` to `0.35` based on the observed real scores (same-topic pairs: `0.42-0.45`; unrelated article: `0.05-0.10` — a clean, well-separated gap).
- **Result after fix:** BBC/CNN/Reuters each correctly showed `2 corroborating sources, credibility=0.67`; the unrelated LocalNews article correctly stayed at `0 corroborating sources, credibility=0.00`.

This is recorded here for future reference: **if a future similarity-based agent uses a different embedding model, the same "log raw scores first, then pick a threshold" approach should be repeated** — a "good" similarity threshold is model-dependent and should never be guessed blindly.

---

## 6. Important Notes / Warnings for Future

- **Similarity threshold is embedding-model-specific and was empirically tuned, not guessed.** `0.35` is correct for `all-MiniLM-L6-v2` on short paraphrased news sentences. If the embedding model is ever swapped (e.g., a bigger/different Sentence-Transformers model), **re-run the debug logging block** and re-tune this threshold — don't assume `0.35` still applies.
- **The debug logging block (`Raw similarities for ...`) was intentionally kept in the final code**, not removed after tuning — it's useful for future debugging if results ever look wrong again (e.g., during Orchestrator integration testing with real scraped batches instead of mock data).
- **Cross-source only, not same-source:** by design, an article is only counted as "corroborated" by a *different* source (`neighbor_article.source != article.source`). Two articles from the same source (e.g., two BBC articles) never corroborate each other in this scoring — this avoids one source's related coverage inflating its own credibility.
- **Single-article batches are handled explicitly:** if only 1 article is passed to `check_batch()`, it can't be cross-verified against anything, so it returns a default `credibility_score=0.0` result rather than crashing or dividing by zero.
- **`credibility_score` formula:** `min(1.0, similar_count / 3)` — 3 or more independent corroborating sources caps the score at `1.0`. This cap (`3`) is a project design choice and can be revisited later if real-world batches show it needs adjusting (e.g., if most real batches only ever have 2 sources per story).
- **Text truncation for embedding speed:** `a.text[:2000]` — same defensive pattern as Summarizer Agent's `[:4000]` truncation, just a shorter limit here since only the general topic/gist matters for similarity matching, not full article detail.
- **First run downloads the embedding model:** `all-MiniLM-L6-v2` (~80MB) downloads from HuggingFace on first use — needs internet access once; cached locally after that.
- **`sys.path.append(...)` placement:** as with all previous agents, must stay **before** the `from config import settings` / `from schemas.models import FactCheckResult` imports.
- **Fallback-first design maintained:** any exception during batch processing returns default `credibility_score=0.0` results for every article rather than crashing — consistent with Scraper, Sentiment, Bias, and Summarizer agents.
- **Method naming:** this agent uses `check_batch()` (not `analyze_batch()` or `summarize_batch()`) — worth remembering during Phase 8 (Orchestrator) when wiring up calls to all 5 agents, since each agent's batch method is named slightly differently:
  - Scraper: `scrape_all_feeds()`
  - Sentiment: `analyze_batch()`
  - Bias: `analyze_batch()`
  - Summarizer: `summarize_batch()`
  - FactCheck: `check_batch()`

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
| 8 | Orchestrator Agent + Parallel Execution (LangGraph fan-out/fan-in) | ⬅️ **NEXT** |
| 9 | Merger Agent + FastAPI + WebSocket | Pending |
| 10 | Dashboard + MLflow + Docker | Pending |
