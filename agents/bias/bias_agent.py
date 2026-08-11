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