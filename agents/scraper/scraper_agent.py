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