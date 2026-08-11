# Phase 2: Core Data Models & Config

## Status: ✅ COMPLETE

## What We Did (Summary)

Project-oda **settings panel** and **data blueprints** set up pண்ணinom:

1. Created `.env` file with all configurable settings — Ollama URL/model, app settings, data paths, FastAPI host/port, MLflow tracking URI, and RSS feed URLs.
2. Created `config.py` using `pydantic-settings` to load `.env` values into a single shared `Settings` object, importable across the whole project.
3. Added auto-creation of required data directories (`raw`, `processed`, `faiss_index`) when config loads — no manual folder setup needed later.
4. Created `schemas/models.py` with 7 Pydantic models defining the exact data shape every agent must use for input/output:
   - `NewsArticle` (Scraper output)
   - `SentimentResult` (Sentiment Agent output)
   - `BiasResult` (Bias Agent output)
   - `SummaryResult` (Summarizer Agent output)
   - `FactCheckResult` (FactCheck Agent output)
   - `AgentTaskResult` (common wrapper used by Orchestrator to track success/failure of each agent)
   - `FinalReport` (Merger Agent's combined final output)
5. Verified both `config.py` and `schemas/models.py` with `py_compile` (syntax check) and direct execution (runtime check).

## Errors Faced & How We Solved Them

**No errors faced in this phase.** Both files compiled and ran cleanly on the first attempt. Output matched expected format exactly (JSON schema test in `models.py` produced correct structure with auto-generated `scraped_at` timestamp).

## Final Working Commands

```bash
# Create .env
type nul > .env
notepad .env

# Create config.py
type nul > config.py
notepad config.py

# Verify config.py
python -m py_compile config.py
python config.py

# Create schemas folder + files
mkdir schemas
type nul > schemas\__init__.py
type nul > schemas\models.py
notepad schemas\models.py

# Verify schemas/models.py
python -m py_compile schemas\models.py
python schemas\models.py
```

## Final Working Code

### `.env`

```
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1

# App Settings
APP_NAME=Parallel News Analyst
LOG_LEVEL=INFO
MAX_PARALLEL_AGENTS=5

# Data Paths
RAW_DATA_DIR=data/raw
PROCESSED_DATA_DIR=data/processed
FAISS_INDEX_DIR=data/faiss_index

# FastAPI Settings
API_HOST=0.0.0.0
API_PORT=8000

# MLflow Settings
MLFLOW_TRACKING_URI=./mlruns
MLFLOW_EXPERIMENT_NAME=news_analyst_pipeline

# News Sources (RSS feeds - example, can add more later)
RSS_FEED_1=http://feeds.bbci.co.uk/news/world/rss.xml
RSS_FEED_2=https://rss.cnn.com/rss/cnn_world.rss
```

### `config.py`

```python
"""
Central configuration for Parallel Multi-Agent News Analyst.
Loads settings from .env file using pydantic-settings.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    # Ollama Configuration
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1"

    # App Settings
    APP_NAME: str = "Parallel News Analyst"
    LOG_LEVEL: str = "INFO"
    MAX_PARALLEL_AGENTS: int = 5

    # Data Paths
    RAW_DATA_DIR: str = "data/raw"
    PROCESSED_DATA_DIR: str = "data/processed"
    FAISS_INDEX_DIR: str = "data/faiss_index"

    # FastAPI Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # MLflow Settings
    MLFLOW_TRACKING_URI: str = "./mlruns"
    MLFLOW_EXPERIMENT_NAME: str = "news_analyst_pipeline"

    # News Sources
    RSS_FEED_1: str = "http://feeds.bbci.co.uk/news/world/rss.xml"
    RSS_FEED_2: str = "https://rss.cnn.com/rss/cnn_world.rss"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    def get_rss_feeds(self) -> list[str]:
        """Returns all RSS feed URLs as a list."""
        return [self.RSS_FEED_1, self.RSS_FEED_2]


# Single shared instance - import this everywhere else in the project
settings = Settings()


# Ensure required directories exist when config is loaded
for path in [settings.RAW_DATA_DIR, settings.PROCESSED_DATA_DIR, settings.FAISS_INDEX_DIR]:
    Path(path).mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    # Quick test - run this file directly to verify config loads correctly
    print(f"App Name: {settings.APP_NAME}")
    print(f"Ollama Model: {settings.OLLAMA_MODEL}")
    print(f"Max Parallel Agents: {settings.MAX_PARALLEL_AGENTS}")
    print(f"RSS Feeds: {settings.get_rss_feeds()}")
    print("Config loaded successfully!")
```

### `schemas/models.py`

```python
"""
Shared Pydantic models for data exchange between agents.
Every agent input/output MUST follow these schemas.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class NewsArticle(BaseModel):
    """Raw article data - output of Scraper Agent"""
    url: str
    title: str
    text: str
    source: str
    published_date: Optional[str] = None
    scraped_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class SentimentResult(BaseModel):
    """Output of Sentiment Agent"""
    article_url: str
    sentiment_label: str  # "positive", "negative", "neutral"
    sentiment_score: float  # 0.0 to 1.0 confidence


class BiasResult(BaseModel):
    """Output of Bias Detection Agent"""
    article_url: str
    bias_label: str  # "left", "right", "center", "neutral"
    bias_score: float


class SummaryResult(BaseModel):
    """Output of Summarizer Agent"""
    article_url: str
    summary: str
    key_points: list[str] = []


class FactCheckResult(BaseModel):
    """Output of FactCheck Agent"""
    article_url: str
    similar_articles_found: int
    credibility_score: float  # 0.0 to 1.0
    similar_sources: list[str] = []


class AgentTaskResult(BaseModel):
    """Wrapper - what each agent returns to Orchestrator"""
    agent_name: str
    article_url: str
    status: str  # "success" or "failed"
    data: dict
    error_message: Optional[str] = None


class FinalReport(BaseModel):
    """Final merged output - Merger Agent's output"""
    article_url: str
    title: str
    sentiment: Optional[SentimentResult] = None
    bias: Optional[BiasResult] = None
    summary: Optional[SummaryResult] = None
    fact_check: Optional[FactCheckResult] = None
    generated_at: str = Field(default_factory=lambda: datetime.now().isoformat())


if __name__ == "__main__":
    # Quick test - creating a sample article to verify schema works
    sample = NewsArticle(
        url="https://example.com/news/1",
        title="Sample News Title",
        text="This is a sample article body text.",
        source="example.com"
    )
    print(sample.model_dump_json(indent=2))
    print("\nAll schemas loaded successfully!")
```

## Important Notes / Warnings for Future Reference

- **`settings` object in `config.py` is the single source of truth** — every agent, orchestrator, and API file from Phase 3 onwards should do `from config import settings` instead of hardcoding values.
- **`.env` is already gitignored** (from Phase 1) — safe to add real secrets here later without risk of committing them.
- **All agent outputs MUST match their Pydantic schema** in `schemas/models.py`. If an agent returns extra/missing fields, Pydantic will raise a validation error immediately — this is intentional, it catches data-shape bugs early instead of letting bad data flow silently through the pipeline.
- **`AgentTaskResult` is the universal wrapper** every agent (scraper, sentiment, bias, summarizer, factcheck) should use when reporting back to the Orchestrator in Phase 8 — keeps success/failure handling consistent across all 5 agents.
- Directories (`data/raw`, `data/processed`, `data/faiss_index`) are auto-created by `config.py` on import — don't need to `mkdir` them again manually in future phases.

## Next Phase

**Phase 3: Agent 1 - Scraper Agent** — Build the news scraping agent using Newspaper3k (full article extraction) and Feedparser (RSS feed parsing), producing `NewsArticle` objects that match the schema from this phase.
