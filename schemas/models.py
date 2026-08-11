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