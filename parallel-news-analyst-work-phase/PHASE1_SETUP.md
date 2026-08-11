# Phase 1: Project Setup & Environment

## Status: ✅ COMPLETE

## What We Did (Summary)

Parallel Multi-Agent News Analyst project-oda foundation set up pண்ணinom:

1. Created project folder structure with separate directories for each agent (scraper, sentiment, bias, summarizer, factcheck), orchestrator, merger, api, dashboard, data storage, models, logs, and MLflow tracking.
2. Created and activated Python virtual environment (`venv`) to isolate project dependencies.
3. Verified Ollama installation for local LLM inference.
4. Created `requirements.txt` with all required packages (LangGraph, CrewAI, AutoGen, Transformers, Sentence-Transformers, FAISS, FastAPI, WebSocket, Plotly, Pandas, Pydantic, MLflow, Newspaper3k, Feedparser).
5. Installed all packages successfully using `--prefer-binary` flag for smooth Windows install.
6. Initialized Git repository and created `.gitignore` to exclude venv, cache, logs, and data files.
7. Verified all packages import correctly with a single test command.

## Folder Structure Created

```
parallel-news-analyst/
├── agents/
│   ├── scraper/
│   ├── sentiment/
│   ├── bias/
│   ├── summarizer/
│   └── factcheck/
├── orchestrator/
├── merger/
├── api/
├── dashboard/
├── data/
│   ├── raw/
│   ├── processed/
│   └── faiss_index/
├── models/
├── logs/
├── tests/
├── mlruns/
├── venv/
├── requirements.txt
└── .gitignore
```

## Errors Faced & How We Solved Them

**No errors faced in this phase.** All package installations and setup steps completed cleanly on the first attempt.

*(Note: We proactively pinned `setuptools<81` in requirements.txt based on lessons learned from previous CrewAI projects, which prevented a known compatibility error before it could happen.)*

## Final Working Commands

```bash
# Folder structure
mkdir parallel-news-analyst
cd parallel-news-analyst
mkdir agents agents\scraper agents\sentiment agents\bias agents\summarizer agents\factcheck
mkdir orchestrator merger api dashboard
mkdir data data\raw data\processed data\faiss_index
mkdir models logs tests mlruns

# Virtual environment
python -m venv venv
venv\Scripts\activate

# Ollama check
ollama --version
ollama list

# Install dependencies
pip install --upgrade pip
pip install --prefer-binary -r requirements.txt

# Git init
git init

# Verification
python -c "import langgraph, langchain, crewai, transformers, sentence_transformers, faiss, fastapi, plotly, pandas, pydantic, mlflow, newspaper, feedparser; print('ALL PACKAGES OK')"
```

## requirements.txt (Final Working Version)

```
langgraph==0.2.39
langchain==0.3.7
langchain-community==0.3.5
crewai==0.80.0
autogen-agentchat==0.4.0.dev8
transformers==4.46.2
sentence-transformers==3.2.1
faiss-cpu==1.9.0
fastapi==0.115.4
uvicorn[standard]==0.32.0
websockets==13.1
plotly==5.24.1
pandas==2.2.3
pydantic==2.9.2
pydantic-settings==2.6.1
mlflow==2.17.2
newspaper3k==0.2.8
feedparser==6.0.11
python-dotenv==1.0.1
lxml[html_clean]==5.3.0
setuptools<81
```

## Important Notes / Warnings for Future Reference

- **Always activate venv first** before running any project command: `venv\Scripts\activate`. Terminal should show `(venv)` prefix.
- **`setuptools<81` is mandatory** — newer setuptools versions break CrewAI compatibility (learned from earlier projects).
- **`--prefer-binary` flag is important** on Windows for heavy ML packages (torch, transformers, faiss) — avoids slow/failing source compilation.
- **`.gitignore` already excludes** `venv/`, `__pycache__/`, `.env`, `data/raw`, `data/processed`, `data/faiss_index`, `mlruns/`, `logs/*.log` — don't accidentally commit these later.
- Ollama was assumed pre-installed from previous projects — if setting this up fresh elsewhere, run `ollama pull llama3.1` before Phase 3 onwards (agents will need it).

## Next Phase

**Phase 2: Core Data Models & Config** — Pydantic schemas for agent inputs/outputs, `.env` setup, and central `config.py`.
