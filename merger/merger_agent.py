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