import sys
import os
import time
import logging
from typing import TypedDict, List, Optional

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from langgraph.graph import StateGraph, END

from config import settings
from agents.scraper.scraper_agent import ScraperAgent
from agents.sentiment.sentiment_agent import SentimentAgent
from agents.bias.bias_agent import BiasAgent
from agents.summarizer.summarizer_agent import SummarizerAgent
from agents.factcheck.factcheck_agent import FactCheckAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class PipelineState(TypedDict, total=False):
    """
    Shared state that flows through the LangGraph graph.

    IMPORTANT: sentiment/bias/summarize/factcheck nodes run in PARALLEL
    (fan-out from scrape). LangGraph's default channel type only accepts
    ONE write per key per step - if 2+ parallel nodes write to the SAME
    key in the same step, it raises InvalidUpdateError. So instead of one
    shared "node_timings" dict (which every parallel node would try to
    write to), each node gets its OWN separate timing key below - no two
    parallel nodes ever write to the same key.
    """
    articles: List
    sentiment_results: List
    bias_results: List
    summary_results: List
    factcheck_results: List
    pipeline_complete: bool
    scrape_time_sec: float
    sentiment_time_sec: float
    bias_time_sec: float
    summarize_time_sec: float
    factcheck_time_sec: float


# ---------------------------------------------------------------------------
# NODE FUNCTIONS
# ---------------------------------------------------------------------------

def scrape_node(state: PipelineState) -> dict:
    logger.info("[NODE: scrape] Starting article scraping...")
    start = time.time()
    scraper = ScraperAgent()
    articles = scraper.scrape_all_feeds()
    duration = time.time() - start
    logger.info(f"[NODE: scrape] Done. {len(articles)} articles scraped in {duration:.1f}s")
    return {"articles": articles, "scrape_time_sec": duration}


def sentiment_node(state: PipelineState) -> dict:
    logger.info("[NODE: sentiment] Starting sentiment analysis...")
    start = time.time()
    agent = SentimentAgent()
    results = agent.analyze_batch(state["articles"])
    duration = time.time() - start
    logger.info(f"[NODE: sentiment] Done. {len(results)} results in {duration:.1f}s")
    return {"sentiment_results": results, "sentiment_time_sec": duration}


def bias_node(state: PipelineState) -> dict:
    logger.info("[NODE: bias] Starting bias detection...")
    start = time.time()
    agent = BiasAgent()
    results = agent.analyze_batch(state["articles"])
    duration = time.time() - start
    logger.info(f"[NODE: bias] Done. {len(results)} results in {duration:.1f}s")
    return {"bias_results": results, "bias_time_sec": duration}


def summarize_node(state: PipelineState) -> dict:
    logger.info("[NODE: summarize] Starting summarization...")
    start = time.time()
    agent = SummarizerAgent()
    results = agent.summarize_batch(state["articles"])
    duration = time.time() - start
    logger.info(f"[NODE: summarize] Done. {len(results)} results in {duration:.1f}s")
    return {"summary_results": results, "summarize_time_sec": duration}


def factcheck_node(state: PipelineState) -> dict:
    logger.info("[NODE: factcheck] Starting fact-check cross-verification...")
    start = time.time()
    agent = FactCheckAgent()
    results = agent.check_batch(state["articles"])
    duration = time.time() - start
    logger.info(f"[NODE: factcheck] Done. {len(results)} results in {duration:.1f}s")
    return {"factcheck_results": results, "factcheck_time_sec": duration}


def aggregate_node(state: PipelineState) -> dict:
    logger.info("[NODE: aggregate] All parallel branches complete. Summary:")
    logger.info(f"  Articles scraped:      {len(state.get('articles', []))}")
    logger.info(f"  Sentiment results:     {len(state.get('sentiment_results', []))}")
    logger.info(f"  Bias results:          {len(state.get('bias_results', []))}")
    logger.info(f"  Summary results:       {len(state.get('summary_results', []))}")
    logger.info(f"  FactCheck results:     {len(state.get('factcheck_results', []))}")
    return {"pipeline_complete": True}


# ---------------------------------------------------------------------------
# GRAPH CONSTRUCTION
# ---------------------------------------------------------------------------

def build_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("scrape", scrape_node)
    graph.add_node("sentiment", sentiment_node)
    graph.add_node("bias", bias_node)
    graph.add_node("summarize", summarize_node)
    graph.add_node("factcheck", factcheck_node)
    graph.add_node("aggregate", aggregate_node)

    graph.set_entry_point("scrape")

    graph.add_edge("scrape", "sentiment")
    graph.add_edge("scrape", "bias")
    graph.add_edge("scrape", "summarize")
    graph.add_edge("scrape", "factcheck")

    graph.add_edge("sentiment", "aggregate")
    graph.add_edge("bias", "aggregate")
    graph.add_edge("summarize", "aggregate")
    graph.add_edge("factcheck", "aggregate")

    graph.add_edge("aggregate", END)

    return graph.compile()


# ---------------------------------------------------------------------------
# MLflow helpers
#
# IMPORTANT: `import mlflow` is done LOCALLY inside this function, NOT at the
# top of the file. Reason: mlflow pulls in pandas/pyarrow/scipy, which load
# a particular native BLAS DLL into the process. If mlflow is imported BEFORE
# torch (via sentiment_agent's `from transformers import pipeline`), torch's
# own native DLL loading (torch\lib\c10.dll) silently conflicts with the
# already-loaded BLAS DLL, causing:
#   OSError: [WinError 1114] A dynamic link library (DLL) initialization
#   routine failed... Error loading "...torch\lib\c10.dll"
# Importing mlflow only AFTER all the agent modules (and therefore torch)
# have already been fully loaded avoids this conflict entirely.
# ---------------------------------------------------------------------------

def _safe_avg(values: list) -> Optional[float]:
    """Returns the average of a list of numbers, or None if the list is empty."""
    return round(sum(values) / len(values), 4) if values else None


def log_run_to_mlflow(final_state: dict, total_time: float):
    """
    Logs one MLflow run for this pipeline execution:
    - Params: model/config choices used (for comparing runs later if these change)
    - Metrics: per-node timing (now read from individual state keys, not a
      shared dict - see PipelineState note above), total time, article count,
      and average scores across sentiment/bias/factcheck results.
    """
    import mlflow  # local import - see module-level note above

    mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
    mlflow.set_experiment(settings.MLFLOW_EXPERIMENT_NAME)

    with mlflow.start_run():
        mlflow.log_param("ollama_model", settings.OLLAMA_MODEL)
        mlflow.log_param("embedding_model", "all-MiniLM-L6-v2")
        mlflow.log_param("similarity_threshold", 0.35)

        # Individual per-node timing keys (replaces the old shared node_timings dict)
        timing_keys = [
            "scrape_time_sec",
            "sentiment_time_sec",
            "bias_time_sec",
            "summarize_time_sec",
            "factcheck_time_sec",
        ]
        for key in timing_keys:
            value = final_state.get(key)
            if value is not None:
                mlflow.log_metric(key, round(value, 2))

        mlflow.log_metric("total_time_sec", round(total_time, 2))

        articles = final_state.get("articles", [])
        mlflow.log_metric("articles_scraped_count", len(articles))

        sentiment_results = final_state.get("sentiment_results", [])
        bias_results = final_state.get("bias_results", [])
        factcheck_results = final_state.get("factcheck_results", [])

        avg_sentiment = _safe_avg([r.sentiment_score for r in sentiment_results])
        avg_bias = _safe_avg([r.bias_score for r in bias_results])
        avg_credibility = _safe_avg([r.credibility_score for r in factcheck_results])

        if avg_sentiment is not None:
            mlflow.log_metric("avg_sentiment_score", avg_sentiment)
        if avg_bias is not None:
            mlflow.log_metric("avg_bias_score", avg_bias)
        if avg_credibility is not None:
            mlflow.log_metric("avg_credibility_score", avg_credibility)

        logger.info("MLflow run logged successfully.")
        logger.info(f"  Tracking URI: {settings.MLFLOW_TRACKING_URI}")
        logger.info(f"  Experiment:   {settings.MLFLOW_EXPERIMENT_NAME}")


if __name__ == "__main__":
    logger.info("Building orchestrator graph...")
    app = build_graph()

    logger.info("Invoking pipeline (this will take a while - live scraping + 4 models loading)...")
    start_time = time.time()

    final_state = app.invoke({
        "articles": [],
        "sentiment_results": [],
        "bias_results": [],
        "summary_results": [],
        "factcheck_results": [],
        "pipeline_complete": False
    })

    total_time = time.time() - start_time

    print("\n--- Pipeline Complete ---")
    print(f"Total time: {total_time:.1f}s")
    print(f"Pipeline complete flag: {final_state.get('pipeline_complete')}")
    print(f"Articles scraped: {len(final_state.get('articles', []))}")
    print(f"Sentiment results: {len(final_state.get('sentiment_results', []))}")
    print(f"Bias results: {len(final_state.get('bias_results', []))}")
    print(f"Summary results: {len(final_state.get('summary_results', []))}")
    print(f"FactCheck results: {len(final_state.get('factcheck_results', []))}")

    log_run_to_mlflow(final_state, total_time)

    if final_state.get("articles"):
        first_url = final_state["articles"][0].url
        print(f"\n--- Sample: First article ({first_url}) across all agents ---")
        sentiment_match = next((r for r in final_state["sentiment_results"] if r.article_url == first_url), None)
        bias_match = next((r for r in final_state["bias_results"] if r.article_url == first_url), None)
        summary_match = next((r for r in final_state["summary_results"] if r.article_url == first_url), None)
        factcheck_match = next((r for r in final_state["factcheck_results"] if r.article_url == first_url), None)

        print(f"Sentiment: {sentiment_match}")
        print(f"Bias: {bias_match}")
        print(f"Summary: {summary_match}")
        print(f"FactCheck: {factcheck_match}")