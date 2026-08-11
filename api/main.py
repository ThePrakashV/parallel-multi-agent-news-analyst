import sys
import os
import logging
import asyncio

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from agents.scraper.scraper_agent import ScraperAgent
from agents.sentiment.sentiment_agent import SentimentAgent
from agents.bias.bias_agent import BiasAgent
from agents.summarizer.summarizer_agent import SummarizerAgent
from agents.factcheck.factcheck_agent import FactCheckAgent
from merger.merger_agent import MergerAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Parallel Multi-Agent News Analyst API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "ok", "message": "News Analyst API is running. Connect to /ws/analyze for live analysis."}


@app.websocket("/ws/analyze")
async def analyze_ws(websocket: WebSocket):
    """
    Runs the full pipeline (scrape -> 4 parallel agents -> merge) and
    streams progress updates over WebSocket as each stage completes,
    finishing with the full list of FinalReport objects as JSON.

    NOTE: the underlying agents (ScraperAgent.scrape_all_feeds(), etc.) are
    SYNCHRONOUS (blocking) functions - built that way in Phases 3-7. Running
    them directly inside this async function would block the event loop and
    freeze the WebSocket connection. So each blocking call is run inside
    `asyncio.get_event_loop().run_in_executor(None, ...)`, which runs it in
    a background thread and lets the event loop stay responsive.
    """
    await websocket.accept()
    logger.info("WebSocket client connected.")

    loop = asyncio.get_event_loop()

    try:
        await websocket.send_json({"stage": "started", "message": "Pipeline started..."})

        # --- Scrape ---
        await websocket.send_json({"stage": "scraping", "message": "Scraping articles from RSS feeds..."})
        scraper = ScraperAgent()
        articles = await loop.run_in_executor(None, scraper.scrape_all_feeds)
        await websocket.send_json({
            "stage": "scraping_done",
            "message": f"Scraped {len(articles)} articles.",
            "count": len(articles)
        })

        if not articles:
            await websocket.send_json({"stage": "error", "message": "No articles scraped. Aborting."})
            await websocket.close()
            return

        # --- 4 parallel agents ---
        await websocket.send_json({"stage": "analyzing", "message": "Running sentiment, bias, summary, factcheck..."})

        sentiment_agent = SentimentAgent()
        bias_agent = BiasAgent()
        summarizer_agent = SummarizerAgent()
        factcheck_agent = FactCheckAgent()

        # Run all 4 agent batches concurrently using asyncio.gather + run_in_executor,
        # mirroring the fan-out pattern from the LangGraph orchestrator (Phase 8).
        sentiment_task = loop.run_in_executor(None, sentiment_agent.analyze_batch, articles)
        bias_task = loop.run_in_executor(None, bias_agent.analyze_batch, articles)
        summary_task = loop.run_in_executor(None, summarizer_agent.summarize_batch, articles)
        factcheck_task = loop.run_in_executor(None, factcheck_agent.check_batch, articles)

        sentiment_results, bias_results, summary_results, factcheck_results = await asyncio.gather(
            sentiment_task, bias_task, summary_task, factcheck_task
        )

        await websocket.send_json({"stage": "analyzing_done", "message": "All 4 agents completed."})

        # --- Merge ---
        await websocket.send_json({"stage": "merging", "message": "Merging results into final reports..."})
        merger = MergerAgent()
        final_reports = merger.merge(articles, sentiment_results, bias_results, summary_results, factcheck_results)

        # --- Send final result ---
        reports_json = [r.model_dump() for r in final_reports]
        await websocket.send_json({
            "stage": "complete",
            "message": f"Analysis complete. {len(final_reports)} reports generated.",
            "reports": reports_json
        })

        logger.info(f"WebSocket pipeline complete. {len(final_reports)} reports sent.")

    except WebSocketDisconnect:
        logger.warning("WebSocket client disconnected before pipeline finished.")
    except Exception as e:
        logger.error(f"WebSocket pipeline failed: {e}")
        try:
            await websocket.send_json({"stage": "error", "message": str(e)})
        except Exception:
            pass  # client may already be gone
    finally:
        try:
            await websocket.close()
        except Exception:
            pass  # already closed
        logger.info("WebSocket connection closed.")