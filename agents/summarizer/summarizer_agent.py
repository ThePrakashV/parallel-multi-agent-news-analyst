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