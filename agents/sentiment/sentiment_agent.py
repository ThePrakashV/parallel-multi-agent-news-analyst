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