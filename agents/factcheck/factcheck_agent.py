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