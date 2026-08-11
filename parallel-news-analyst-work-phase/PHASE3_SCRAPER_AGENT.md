# Phase 3: Agent 1 - Scraper Agent

## Status: ✅ COMPLETE

## Concept - Simple Analogy (as explained during this phase)

Think of this agent as an **assistant standing at a newspaper stand**:

1. First, it grabs the **headline list** from different newspaper companies (BBC, CNN) — this is the RSS feed step. A quick "what's in the news today" list, just titles + links, nothing heavy.
2. Then it picks an interesting headline and **goes and reads the full article** — this is the Newspaper3k scraping step. Title, full text, published date all get pulled out.
3. Finally it organizes everything into a **standard format** (the `NewsArticle` schema from Phase 2) and hands it off to the next station (Sentiment Agent).

**Feedparser** = the RSS feed reader → gets "what news happened today" as a list (headline + link only).
**Newspaper3k** = the article reader → goes to that link and actually extracts the full article content (title, body text, image, date).

Together: Feedparser says "go here," Newspaper3k goes there and reads what's inside.

## What We Did (Full Step-by-Step Walkthrough)

### Step 1 — Created the Scraper Agent files
```bash
type nul > agents\scraper\__init__.py
type nul > agents\scraper\scraper_agent.py
notepad agents\scraper\scraper_agent.py
```
Built a `ScraperAgent` class inside `agents/scraper/scraper_agent.py` with three core methods:
- `get_article_links(feed_url)` — parses an RSS feed with Feedparser, returns a lightweight list of `{title, link, published}` dicts (max controlled by `max_articles_per_feed`).
- `extract_full_article(url, source)` — uses Newspaper3k's `Article` class to `download()` and `parse()` a URL, pulling out title, full text, and published date. Returns a `NewsArticle` Pydantic object (from Phase 2 schema) or `None` if extraction fails/is too short.
- `scrape_all_feeds()` — the main entry point. Loops through every RSS feed in `settings.get_rss_feeds()` (from `config.py`), calls the two methods above for each entry, and returns the final list of `NewsArticle` objects.

Design decisions explained at the time:
- `sys.path.append(...)` was placed **before** the local imports (`from schemas.models import NewsArticle`, `from config import settings`) — this is our established fix from previous projects (AutoGen/Research system) for Python not finding project-root modules when a script is run directly from a subfolder.
- A **50-character minimum check** was added on extracted text — if Newspaper3k returns an empty or near-empty body (common with paywalled or JS-heavy sites), the article is treated as a failed extraction and silently skipped rather than passed downstream as junk data.
- A `try/except` wraps the entire `extract_full_article()` call — so one dead link or network hiccup logs a message and moves on, instead of crashing the whole scraping run.

### Step 2 — Verified syntax before running
```bash
python -m py_compile agents\scraper\scraper_agent.py
```
Purpose: catch typos/syntax errors early, before spending time on a live network run. Command returned no output — meaning the file compiled cleanly with no syntax issues.

### Step 3 — Ran the Scraper Agent live (real internet test)
```bash
python agents\scraper\scraper_agent.py
```
This was flagged in advance as needing an active internet connection, since it hits real BBC/CNN RSS feeds and downloads real article pages — not a mock/dummy test.

## Actual Output Received (from Prakash's run)

The script printed progress logs while fetching each feed and extracting each article, followed by a final summary block and per-article details. Confirmed from the screenshot shared:

```
...
URL: https://www.bbc.co.uk/news/articles/cy8mjd19xm7o?at_medium=RSS&at_campaign=rss
Text preview: The administration has sought to assure Americans that US missile stockpiles remain robust, even after the military used vast quantities of difficult-...
--------------------------------------------------
Title: Gianni Infantino: Uefa says Fifa's backing of its president 'changes nothing'
URL: https://www.bbc.co.uk/sport/football/articles/c2k74yevgzwo?at_medium=RSS&at_campaign=rss
Text preview: Uefa is in something of a pickle as it tries to get rid of Infantino.

The easiest route to success was the slow turning of the vice throughout thi
s w...
--------------------------------------------------

(venv) D:\project\parallel-news-analyst>
```

- Real BBC articles were successfully scraped and extracted with correct `title`, `url`, and `text` content.
- The program ran to completion and returned cleanly to the `(venv)` prompt — **no crash, no traceback, no exceptions**.
- Article text was real, readable body content (not empty/junk), confirming the 50-character safety check and Newspaper3k extraction both worked correctly.

## Errors Faced & How We Solved Them

**No errors were faced in this phase.** Both the syntax check (`py_compile`) and the live run (`python agents\scraper\scraper_agent.py`) succeeded on the very first attempt — no import errors, no network exceptions, no Pydantic validation failures, no crashes.

This is recorded explicitly (rather than left blank) so that in the future, if a similar error *does* show up in a later phase or a re-run of this file, Prakash can confidently know it's a **new** issue — not something that was already fought through and left unresolved in Phase 3.

*(For reference, the recurring Windows-specific issues from earlier projects — `pyautogen`/`autogen-agentchat` conflicts, `setuptools` version, `sys.path.append()` ordering — were all pre-empted proactively in Phase 1–3 code/setup, which is likely why this phase had a clean run.)*

## Final Working Commands

```bash
# Create scraper agent files
type nul > agents\scraper\__init__.py
type nul > agents\scraper\scraper_agent.py
notepad agents\scraper\scraper_agent.py

# Verify syntax
python -m py_compile agents\scraper\scraper_agent.py

# Run and test (requires internet connection)
python agents\scraper\scraper_agent.py
```

## Final Working Code

### `agents/scraper/scraper_agent.py`

```python
"""
Scraper Agent - Fetches news from RSS feeds and extracts full article content.
Uses Feedparser (get article links) + Newspaper3k (extract full text).
"""

import sys
import os

# IMPORTANT: sys.path.append must come BEFORE local imports
# This lets Python find config.py and schemas/ from project root
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import feedparser
from newspaper import Article
from datetime import datetime
from schemas.models import NewsArticle
from config import settings


class ScraperAgent:
    """Agent responsible for fetching and extracting news articles."""

    def __init__(self, max_articles_per_feed: int = 5):
        self.max_articles_per_feed = max_articles_per_feed
        self.rss_feeds = settings.get_rss_feeds()

    def get_article_links(self, feed_url: str) -> list[dict]:
        """
        Step 1: Parse an RSS feed and return basic entry info (title + link).
        This is the 'headline list' step.
        """
        parsed_feed = feedparser.parse(feed_url)
        entries = []

        for entry in parsed_feed.entries[: self.max_articles_per_feed]:
            entries.append({
                "title": entry.get("title", "No Title"),
                "link": entry.get("link", ""),
                "published": entry.get("published", None),
            })

        return entries

    def extract_full_article(self, url: str, source: str) -> NewsArticle | None:
        """
        Step 2: Given a URL, download and parse the full article content.
        This is the 'read the full article' step.
        """
        try:
            article = Article(url)
            article.download()
            article.parse()

            if not article.text or len(article.text.strip()) < 50:
                # Article body too short/empty - likely a failed extraction
                return None

            return NewsArticle(
                url=url,
                title=article.title or "Untitled",
                text=article.text,
                source=source,
                published_date=str(article.publish_date) if article.publish_date else None,
            )
        except Exception as e:
            print(f"[ScraperAgent] Failed to extract article from {url}: {e}")
            return None

    def scrape_all_feeds(self) -> list[NewsArticle]:
        """
        Main entry point: goes through all configured RSS feeds,
        gets article links, then extracts full content for each.
        """
        all_articles = []

        for feed_url in self.rss_feeds:
            print(f"[ScraperAgent] Fetching feed: {feed_url}")
            entries = self.get_article_links(feed_url)

            for entry in entries:
                print(f"[ScraperAgent] Extracting: {entry['title'][:60]}...")
                article = self.extract_full_article(entry["link"], source=feed_url)

                if article:
                    all_articles.append(article)

        return all_articles


if __name__ == "__main__":
    # Quick test - run this file directly to test the scraper
    agent = ScraperAgent(max_articles_per_feed=2)
    articles = agent.scrape_all_feeds()

    print(f"\n{'='*50}")
    print(f"Total articles scraped: {len(articles)}")
    print(f"{'='*50}\n")

    for a in articles:
        print(f"Title: {a.title}")
        print(f"URL: {a.url}")
        print(f"Text preview: {a.text[:150]}...")
        print("-" * 50)
```

## Test Results (Verified Live)

Successfully scraped real articles from BBC RSS feed, including:
- A US missile stockpile article (title, URL, and text preview extracted correctly)
- A Gianni Infantino / UEFA football article (title, URL, and text preview extracted correctly)

Program completed with no crashes and returned cleanly to the terminal prompt.

## Important Notes / Warnings for Future Reference

- **Internet connection is required** to run this agent — it hits live RSS feeds and article URLs.
- **Not every article will extract successfully.** Some sites use paywalls, JavaScript-heavy rendering, or block scrapers — these get silently skipped (return `None`) rather than crashing the whole run. A total count lower than `max_articles_per_feed × number_of_feeds` is expected and normal.
- **`max_articles_per_feed` is configurable** in `ScraperAgent(max_articles_per_feed=N)` — keep it low (2-5) during testing to avoid long run times and unnecessary load on news sites.
- **RSS feed URLs live in `.env`** (`RSS_FEED_1`, `RSS_FEED_2`) — add more feeds there and extend `get_rss_feeds()` in `config.py` if more sources are needed later.
- **Output is a list of `NewsArticle` Pydantic objects** — this is exactly what the Sentiment Agent (Phase 4) will receive as input, keeping the pipeline's data shape consistent.

## Next Phase

**Phase 4: Agent 2 - Sentiment Analysis Agent** — Use Transformers (Hugging Face) to analyze each scraped article's sentiment (positive/negative/neutral) and produce `SentimentResult` objects.
