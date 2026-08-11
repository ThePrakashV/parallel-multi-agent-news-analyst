# 📰 Parallel Multi-Agent News Analyst

A parallel multi-agent AI pipeline that scrapes live news, then analyzes every article simultaneously across **sentiment, bias, summarization, and cross-source fact-checking** — orchestrated with LangGraph, served over FastAPI/WebSocket, visualized in a live Streamlit dashboard, tracked with MLflow, and fully containerized with Docker.

---

## Architecture

```
┌─────────────┐
│   Scraper   │  (RSS feeds → live articles)
│    Agent    │
└──────┬──────┘
       │  fan-out (parallel)
       ├─────────────┬─────────────┬─────────────┐
       ▼             ▼             ▼             ▼
┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐
│ Sentiment │ │   Bias    │ │Summarizer │ │ FactCheck │
│   Agent   │ │   Agent   │ │   Agent   │ │   Agent   │
└─────┬─────┘ └─────┬─────┘ └─────┬─────┘ └─────┬─────┘
      │             │             │             │
      └─────────────┴──────┬──────┴─────────────┘
                    fan-in  ▼
              ┌─────────────────────┐
              │   Merger Agent      │  → FinalReport per article
              └──────────┬──────────┘
                         ▼
      ┌──────────────────────────────────────┐
      │  FastAPI + WebSocket (live progress)  │
      └──────────────────┬─────────────────────┘
                         ▼
              ┌─────────────────────┐
              │  Streamlit Dashboard │  (Plotly charts, article cards)
              └─────────────────────┘

   Every full run → logged to MLflow (timings, article count, avg scores)
```

**Orchestration:** LangGraph `StateGraph` with a fan-out/fan-in pattern — the 4 analysis agents run **concurrently** against the same scraped batch, cutting total pipeline time versus running them sequentially.

---

## Features

- 🔴 **Live RSS scraping** — pulls real, current news articles (Newspaper3k + Feedparser)
- 🧠 **5 parallel AI agents**:
  - **Sentiment** — HuggingFace Transformers (DistilBERT)
  - **Bias** — Ollama (local LLM, zero-shot classification)
  - **Summarizer** — Ollama (structured summary + key points)
  - **FactCheck** — Sentence-Transformers + FAISS cosine-similarity cross-source corroboration
- ⚡ **True parallel execution** — LangGraph fan-out/fan-in graph, not sequential calls
- 🔌 **Real-time WebSocket API** — FastAPI streams live pipeline progress stage-by-stage
- 📊 **Interactive dashboard** — Streamlit + Plotly, sentiment/bias/credibility charts, per-article detail cards
- 📈 **Experiment tracking** — every run logged to MLflow (per-node timing, article count, average scores)
- 🐳 **Fully containerized** — Docker Compose spins up API + Dashboard; connects to a host-run Ollama instance

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent orchestration | LangGraph |
| Scraping | Newspaper3k, Feedparser |
| Sentiment analysis | HuggingFace Transformers (DistilBERT) |
| Bias detection & summarization | Ollama (llama3.1) |
| Fact-checking / similarity | Sentence-Transformers, FAISS |
| Data validation | Pydantic |
| Backend API | FastAPI, WebSocket, Uvicorn |
| Dashboard | Streamlit, Plotly, Pandas |
| Experiment tracking | MLflow |
| Containerization | Docker, Docker Compose |

---

## Project Structure

```
parallel-news-analyst/
├── agents/
│   ├── scraper/scraper_agent.py
│   ├── sentiment/sentiment_agent.py
│   ├── bias/bias_agent.py
│   ├── summarizer/summarizer_agent.py
│   └── factcheck/factcheck_agent.py
├── orchestrator/orchestrator.py      # LangGraph fan-out/fan-in + MLflow logging
├── merger/merger_agent.py            # Combines all agent outputs per article
├── api/main.py                       # FastAPI + WebSocket endpoint
├── dashboard/app.py                  # Streamlit + Plotly dashboard
├── schemas/models.py                 # Shared Pydantic schemas
├── config.py                         # Central settings
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── docs/                             # Phase-by-phase build documentation
```

---

## Setup

### Prerequisites
- Python 3.11
- [Ollama](https://ollama.com) installed and running locally, with the `llama3.1` model pulled:
  ```bash
  ollama pull llama3.1
  ollama serve
  ```
- Docker Desktop (optional, for containerized run)

### Local (non-Docker) setup

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Run the full pipeline once (CLI, with MLflow logging):
```bash
python orchestrator/orchestrator.py
```

Start the API (Terminal 1):
```bash
uvicorn api.main:app --reload --reload-dir api --port 8000
```

Start the dashboard (Terminal 2):
```bash
streamlit run dashboard/app.py
```

Then open **http://localhost:8501** and click **Run Analysis**.

View MLflow experiment history:
```bash
mlflow ui --backend-store-uri ./mlruns
```
Open **http://127.0.0.1:5000**.

### Docker setup

Ollama must still run on the **host** machine (not containerized):
```bash
ollama serve
```

Build and start both containers:
```bash
docker compose build
docker compose up -d
```

- API: **http://localhost:8000**
- Dashboard: **http://localhost:8501**

---

## How It Works

1. **Scraper Agent** pulls the latest articles from configured RSS feeds.
2. The **Orchestrator** (LangGraph) fans that batch out to 4 agents **in parallel**: Sentiment, Bias, Summarizer, FactCheck.
3. **FactCheck Agent** embeds every article (Sentence-Transformers) and cross-checks it against the rest of the batch (FAISS cosine similarity) — articles corroborated by multiple independent sources score a higher credibility rating.
4. Once all 4 branches finish, the **Merger Agent** combines everything into one `FinalReport` per article.
5. The **FastAPI WebSocket** endpoint streams progress live (`scraping` → `analyzing` → `merging` → `complete`) and returns the final reports as JSON.
6. The **Streamlit dashboard** visualizes the batch: sentiment distribution, bias distribution, per-article credibility, and expandable detail cards.
7. Every full run is logged to **MLflow** — parameters (model choices) and metrics (timings, article count, average scores) — for comparing runs over time.

---

## Build Phases

This project was built incrementally across 10 phases, each fully documented (see `docs/`):

| Phase | What |
|---|---|
| 1 | Project setup & environment |
| 2 | Core Pydantic data models & config |
| 3 | Scraper Agent |
| 4 | Sentiment Agent |
| 5 | Bias Detection Agent |
| 6 | Summarizer Agent |
| 7 | FactCheck Agent (Sentence-Transformers + FAISS) |
| 8 | Orchestrator — LangGraph parallel fan-out/fan-in |
| 9 | Merger Agent + FastAPI + WebSocket |
| 10 | Dashboard (Plotly/Streamlit) + MLflow + Docker |

---

## Notes

- FactCheck credibility scores reflect **cross-source corroboration within the scraped batch**, not an external fact-checking database — a batch of unrelated headlines will correctly show low/zero credibility scores across the board, since there's nothing to corroborate against.
- Ollama runs on the host, not in a container, to avoid duplicating multi-GB model weights inside the Docker image.
- `torch` currently installs its default GPU-capable build even though this project only performs CPU inference; pinning a CPU-only wheel is a planned optimization to reduce image size.

---

## License

MIT
