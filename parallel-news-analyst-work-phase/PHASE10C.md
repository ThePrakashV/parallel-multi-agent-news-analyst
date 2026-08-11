# Phase 10 (Part C) — Docker Containerization

**Project:** Parallel Multi-Agent News Analyst
**Status:** ✅ DONE (Final part of Phase 10 — Phase 10 and the entire 10-phase project are now complete)

---

## 1. Summary of What We Did

Containerized the full application into two Docker services using Docker Compose:

- **`api`** — the FastAPI + WebSocket backend (Phase 9), running the full orchestrator pipeline
- **`dashboard`** — the Streamlit dashboard (Part 10A), rendering live pipeline results as charts

Both services build from a single shared `Dockerfile` (same codebase, different startup commands via `docker-compose.yml`). Ollama (the local LLM used by Bias and Summarizer agents) is **not** containerized — it continues running on the Windows host, and the `api` container reaches it via Docker's special `host.docker.internal` hostname.

**Approach decision:** kept Ollama on the host rather than adding a third Ollama container, since Ollama already runs reliably on Windows from all prior phases, and containerizing a local LLM server with model weights would significantly increase image size and complexity for no real benefit at this project's scope.

### Concept — Simple Analogy

Docker is like a **shipping container**. Up to this phase, the app's environment (exact Python version, exact package versions, OS-level settings) only existed correctly on this one Windows machine — running it anywhere else would mean manually redoing all that setup. Packaging the app into a Docker container seals the *entire* environment (Python, libraries, code) into one portable box that can be started identically on any machine with Docker installed, using a single command (`docker compose up`) instead of a fresh manual install.

---

## 2. Full Command Sequence (in exact order run)

```cmd
docker --version
docker compose version
```

```cmd
pip freeze > requirements.txt
```
→ First attempt run **without venv activated**, producing only 37 lines (global Python packages, not the project's actual dependencies). Fixed:
```cmd
venv\Scripts\activate
pip freeze > requirements.txt
find /c /v "" requirements.txt
```
→ 227 lines (full venv, including many packages from other, unrelated projects sharing this venv).

```cmd
type nul > .dockerignore
notepad .dockerignore
```
→ paste ignore rules → Ctrl+S → close

```cmd
type nul > Dockerfile
notepad Dockerfile
```
→ paste Dockerfile → Ctrl+S → close

```cmd
type nul > docker-compose.yml
notepad docker-compose.yml
```
→ paste compose config → Ctrl+S → close

```cmd
notepad dashboard\app.py
```
→ updated `WS_URL` to read from an environment variable (needed for container-to-container networking) → Ctrl+S → close

```cmd
docker compose build
```
→ Failed: `ERROR: Could not find a version that satisfies the requirement pywin32==312` (see Section 4, Error 1). Diagnosed:
```cmd
findstr /i "pywin32" requirements.txt
```
→ Removed the line via Notepad (first attempt didn't save correctly — confirmed via re-running `findstr`), then fixed properly using `findstr /v` to rebuild the file:
```cmd
findstr /v /i "pywin32" requirements.txt > requirements_clean.txt
del requirements.txt
ren requirements_clean.txt requirements.txt
findstr /i "pywin32" requirements.txt
find /c /v "" requirements.txt
```

```cmd
docker compose build --progress plain > docker_build_log.txt 2>&1
notepad docker_build_log.txt
```
→ Failed again, this time with `ERROR: ResolutionImpossible` — a genuine dependency conflict between `protobuf==5.29.6` (pinned) and `autogen-core==0.4.0.dev8` (requires `protobuf~=4.25.1`), an unrelated package from a different project sharing this venv (see Section 4, Error 2).

Rewrote `requirements.txt` from scratch as a **curated, minimal list** containing only packages this project actually imports:
```cmd
notepad requirements.txt
```
→ Ctrl+A → Delete → paste curated ~28-line list → Ctrl+S → close

```cmd
docker compose build --progress plain > docker_build_log.txt 2>&1
notepad docker_build_log.txt
```
→ Success — both images built (`parallel-news-analyst-api`, `parallel-news-analyst-dashboard`), confirmed via the log tail showing `Image ... Built` for both.

```cmd
docker compose up -d
docker compose ps
```
→ Both containers running.

Confirmed `ollama serve` running on the Windows host, then tested in browser:
```
http://localhost:8000
http://localhost:8501
```
→ Full pipeline ran successfully end-to-end from inside the containers, dashboard rendered charts and article details correctly (see Section 3).

---

## 3. Full Step-by-Step Walkthrough with Actual Output

### Step 1 — Confirmed Docker installation

```cmd
docker --version
docker compose version
```

Output:
```
Docker version 29.6.2, build dfc4efb
Docker Compose version v5.3.1
```

### Step 2 — Generated `requirements.txt` (first attempt, wrong — venv not active)

```cmd
pip freeze > requirements.txt
find /c /v "" requirements.txt
```

Output showed only **37 lines** — the terminal prompt did not show `(venv)`, meaning this had captured the **global** Python installation's packages, not the project's actual virtual environment dependencies.

### Step 3 — Fixed by activating venv first

```cmd
venv\Scripts\activate
pip freeze > requirements.txt
find /c /v "" requirements.txt
```

Output: **227 lines** — the full, correct venv package list. (This venv is shared across several of this developer's projects, so it includes many packages beyond what this specific project actually uses — a fact that became directly relevant later in Errors 1 and 2 below.)

### Step 4 — Created `.dockerignore`

```cmd
type nul > .dockerignore
notepad .dockerignore
```

Pasted:
```
venv/
__pycache__/
*.pyc
.git/
.gitignore
mlruns/
logs/
data/raw/
data/processed/
data/faiss_index/
*.md
.env
```

### Step 5 — Created `Dockerfile`

```cmd
type nul > Dockerfile
notepad Dockerfile
```

Pasted the Dockerfile content (see Section 5).

### Step 6 — Created `docker-compose.yml`

```cmd
type nul > docker-compose.yml
notepad docker-compose.yml
```

Pasted the compose config defining two services (`api`, `dashboard`), both building from the same `Dockerfile`, with the `api` service given `host.docker.internal:host-gateway` access so it can reach Ollama running on the Windows host.

### Step 7 — Updated `dashboard/app.py` for container networking

```cmd
notepad dashboard\app.py
```

Changed the hardcoded `WS_URL = "ws://127.0.0.1:8000/ws/analyze"` (from Part 10A) to read from an environment variable with a local-dev fallback:
```python
WS_URL = os.environ.get("WS_URL", "ws://127.0.0.1:8000/ws/analyze")
```
This was necessary because inside a container, `127.0.0.1` refers to the container's *own* loopback interface — not the `api` container. `docker-compose.yml` sets `WS_URL=ws://api:8000/ws/analyze` for the `dashboard` service, using Docker Compose's built-in service-name DNS resolution (`api` resolves to the API container's internal address).

### Step 8 — First build attempt (failed: `pywin32`)

```cmd
docker compose build
```

**Actual error (relevant excerpt):**
```
ERROR: Ignored the following versions that require a different python version: ...
ERROR: Could not find a version that satisfies the requirement pywin32==312 (from versions: none)
ERROR: No matching distribution found for pywin32==312
target dashboard: failed to solve: process "/bin/sh -c pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt" did not complete successfully: exit code: 1
```

`pywin32` is a **Windows-only** package (Windows API bindings) that had ended up in the freeze from other Windows-specific tooling on this machine. It cannot be installed inside the Linux-based `python:3.11-slim` container image at all.

### Step 9 — Removed `pywin32` (first attempt didn't take effect)

```cmd
findstr /i "pywin32 pypiwin32 win32" requirements.txt
```
Confirmed only `pywin32==312` matched (no other Windows-only variants present).

Opened Notepad, located and deleted the line, saved, and re-checked:
```cmd
findstr /i "pywin32" requirements.txt
```
**This still showed `pywin32==312`** — the Notepad edit had not actually saved correctly (likely selected/deleted the wrong line or the save didn't take). Rebuilt the build log to confirm the file state hadn't changed:
```cmd
docker compose build --progress plain > docker_build_log.txt 2>&1
```
Same `pywin32` error reproduced, confirming the file was still unmodified.

### Step 10 — Reliably removed `pywin32` via command-line filtering

```cmd
findstr /v /i "pywin32" requirements.txt > requirements_clean.txt
del requirements.txt
ren requirements_clean.txt requirements.txt
findstr /i "pywin32" requirements.txt
```
The last command returned **no output** (empty match), confirming `pywin32` was now fully gone from the file — this approach was used instead of manual Notepad editing specifically because the manual edit had silently failed to save in Step 9.

### Step 11 — Second build attempt (failed: dependency conflict)

```cmd
docker compose build --progress plain > docker_build_log.txt 2>&1
notepad docker_build_log.txt
```

**Actual error (relevant excerpt):**
```
ERROR: Cannot install -r requirements.txt (line 15) and protobuf==5.29.6 because these package versions have conflicting dependencies.

The conflict is caused by:
    The user requested protobuf==5.29.6
    autogen-core 0.4.0.dev8 depends on protobuf~=4.25.1

ERROR: ResolutionImpossible: for help visit https://pip.pypa.io/en/latest/topics/dependency-resolution/#dealing-with-dependency-conflicts
```

This was a **real, unresolvable** pip dependency conflict (not a typo or missing package): `autogen-core` — a package from an entirely different, unrelated AI-agent project sharing this same Python venv — hard-pins an old `protobuf` version, while `mlflow` and other packages actually used by *this* project pull in a much newer `protobuf`. Since the full `pip freeze` output included `autogen-core` (and many other unrelated packages: `crewai`, `chromadb`, `lancedb`, `instructor`, `litellm`, etc.), pip's resolver correctly refused to install a set of versions that could satisfy everyone.

### Step 12 — Rewrote `requirements.txt` as a curated, minimal list

Rather than trying to resolve every cross-project conflict in the full 227-line freeze, `requirements.txt` was rewritten from scratch to contain **only the packages this specific project actually imports** (traced from `agents/`, `orchestrator/`, `merger/`, `api/`, `dashboard/`, `schemas/`, and `config.py`):

```cmd
notepad requirements.txt
```

Ctrl+A → Delete → pasted the curated list (~28 lines, shown in full in Section 5) → Ctrl+S → closed Notepad.

### Step 13 — Third build attempt (success)

```cmd
docker compose build --progress plain > docker_build_log.txt 2>&1
```

This build took approximately **32 minutes** (~1900 seconds), dominated by downloading `torch` and its CUDA/NVIDIA GPU dependencies (`nvidia-cublas`, `nvidia-cudnn`, `nvidia-cusparselt`, etc. — several hundred MB each) even though this project only needs CPU-only PyTorch. pip's dependency resolver pulled these in automatically as part of satisfying `torch==2.13.0`'s declared requirements, since a plain `torch==2.13.0` pin on Linux defaults to a GPU-capable build.

**Actual terminal output (tail — success):**
```
#11 1899.8 Successfully installed Flask-3.1.3 Mako-1.4.1 Pillow-12.3.0 PyYAML-6.0.3 alembic-1.19.1 altair-6.2.2 ... torch-2.13.0 ... transformers-4.46.2 ...
#11 DONE 1901.6s

#12 [dashboard 6/6] COPY . .
#12 DONE 0.9s
#12 [api 6/6] COPY . .
#12 DONE 0.9s

#13 [api] exporting to image
#13 naming to docker.io/library/parallel-news-analyst-api:latest done

#14 [dashboard] exporting to image
#14 naming to docker.io/library/parallel-news-analyst-dashboard:latest done

 Image parallel-news-analyst-api Built
 Image parallel-news-analyst-dashboard Built
```

Both images built successfully with no errors.

### Step 14 — Started the containers

```cmd
docker compose up -d
docker compose ps
```

Both containers (`news-analyst-api`, `news-analyst-dashboard`) came up and showed as running.

### Step 15 — Verified end-to-end functionality from inside Docker

Confirmed `ollama serve` was running on the Windows host (required for the containerized `api` service's Bias and Summarizer agents to reach it via `host.docker.internal`).

Opened `http://localhost:8000` — confirmed the FastAPI root endpoint responded correctly from the container.

Opened `http://localhost:8501` — the Streamlit dashboard loaded, and clicking **"Run Analysis"** ran the **full pipeline entirely from inside the Docker containers** (API container → host-running Ollama → back to API container → dashboard container over the `api`/`dashboard` Docker network):

**Confirmed results (from screenshots):**
- **Overview:** Total Articles: 5, Avg Credibility Score: 0.00, Avg Sentiment Score: 0.94
- **Sentiment Distribution:** 80% positive, 20% negative (donut chart)
- **Bias Distribution:** 3 center, 1 right, 1 left (bar chart)
- **Article Details:** expandable cards rendered correctly, including a fully-populated example (a Gaza ceasefire/Netanyahu-related article) showing full summary text, 3 key points, and a working "Read original article" link

This confirmed the entire multi-container, cross-network pipeline (dashboard container → API container → host Ollama → back through all 4 parallel agents → merged report → back to the dashboard container) worked correctly end-to-end, matching the same quality of output seen in all prior non-containerized runs (Phases 8, 9, 10A).

---

## 4. Errors Faced & How We Solved Them

**Error 1: `ERROR: Could not find a version that satisfies the requirement pywin32==312`**

- **Symptom:** the very first `docker compose build` failed while installing `requirements.txt`, unable to find any distribution of `pywin32==312` for the container's Linux/`manylinux` platform.
- **Root cause:** `pywin32` is a **Windows-only** package (it wraps the Win32 API) that had ended up in this shared venv from other Windows-specific tooling used across this developer's various local projects. It has no Linux build and cannot be installed inside `python:3.11-slim` (a Debian-based Linux image) under any circumstances — this isn't a version-pinning issue, it's a fundamentally platform-incompatible dependency.
- **Fix attempted first (failed silently):** opened `requirements.txt` in Notepad, located the `pywin32==312` line, and deleted it — but a subsequent `findstr /i "pywin32" requirements.txt` check still showed the line present, meaning the Notepad edit had not actually been saved correctly (or the wrong line had been affected). This was caught only because the verification check was run *after* the "fix," rather than assuming the edit worked.
- **Real fix:** used command-line text filtering instead of manual Notepad editing, to make the removal both deterministic and independently verifiable:
  ```cmd
  findstr /v /i "pywin32" requirements.txt > requirements_clean.txt
  del requirements.txt
  ren requirements_clean.txt requirements.txt
  ```
  (`findstr /v` = invert match, i.e., "copy every line that does NOT contain 'pywin32'" into a new file, then swap it in for the original.)
- **Lesson recorded for future phases:** when removing a specific line from a large generated file (like a 227-line `requirements.txt`), prefer a command-line find/filter approach over manual Notepad deletion when the file is large or the edit needs to be scripted/repeatable — and **always verify the removal with a fresh search command** rather than trusting that a manual edit + save succeeded.

**Error 2: `ERROR: ResolutionImpossible` — genuine `protobuf` version conflict between unrelated projects' dependencies**

- **Symptom:** after fixing Error 1, the next build attempt failed with pip's dependency resolver reporting an unsatisfiable conflict: the freeze had pinned `protobuf==5.29.6`, but `autogen-core==0.4.0.dev8` (a completely separate package, unrelated to this News Analyst project) hard-requires `protobuf~=4.25.1`. No single `protobuf` version could satisfy both constraints simultaneously.
- **Root cause:** the original `requirements.txt` was generated via a full `pip freeze` of this developer's shared virtual environment — which is used across **multiple different AI projects** (this News Analyst project, plus prior projects using AutoGen, CrewAI, LangChain-based stock analysis, etc., per the developer's project history). A full freeze captures every package installed in that venv, regardless of which specific project actually uses it, so packages entirely unrelated to this project (`autogen-core`, `crewai`, `chromadb`, `lancedb`, `instructor`, `litellm`, and many more) were included and their conflicting version constraints were passed straight through to pip inside the container build — even though this project's own code never imports any of them.
- **Fix:** rewrote `requirements.txt` from scratch as a **curated, minimal dependency list**, containing only the packages actually imported anywhere in this project's own source files (`agents/`, `orchestrator/`, `merger/`, `api/`, `dashboard/`, `schemas/models.py`, `config.py`) — roughly 28 top-level packages instead of 227. This eliminated the conflict entirely, since `autogen-core` (and everything else unrelated) was no longer part of the installed set at all; pip's resolver correctly picked compatible transitive versions for the much smaller, focused dependency graph.
- **Lesson recorded for future phases:** **`pip freeze` is not a safe way to generate `requirements.txt` for a project when the venv is shared across multiple unrelated projects.** A full freeze captures everything installed, not just what the current project needs, and can silently smuggle in version constraints from completely unrelated packages that only surface as conflicts once something tries to actually resolve the full set (like a fresh Docker build does, but a normal `pip install` into an already-satisfied venv would not). Going forward, for any project sharing this venv, prefer either (a) maintaining a small, curated `requirements.txt` by hand (as done here), or (b) using a dedicated, per-project virtual environment from the start, so `pip freeze` naturally only reflects that project's own dependencies.

**Non-error observation: unnecessary CUDA/GPU packages inflating build size and time**

- **Symptom:** the successful build still took ~32 minutes, with by far the largest chunk of that time spent downloading massive NVIDIA CUDA packages (`nvidia-cudnn-cu13` at 366MB, `nvidia-cusparselt-cu13` at 170MB, `nvidia-nccl-cu13` at 206MB, `nvidia-cusolver` at 200MB, and several others), none of which this CPU-only project actually needs.
- **Cause:** pinning `torch==2.13.0` without any CPU-specific index/build tag causes pip to resolve the default (GPU-capable) PyTorch wheel on Linux, which declares these NVIDIA packages as dependencies even when no GPU will ever be used in this container.
- **Not fixed in this phase** (functionally the build works correctly and all agents run fine on CPU as designed) — but noted here as a **worthwhile future optimization**: pinning a CPU-only torch build (e.g., via the official PyTorch CPU wheel index, `--index-url https://download.pytorch.org/whl/cpu`) would likely cut image size by several hundred MB to over a gigabeyond, and meaningfully speed up future rebuilds.

---

## 5. Final Working Code / Configuration

### `.dockerignore`

```
venv/
__pycache__/
*.pyc
.git/
.gitignore
mlruns/
logs/
data/raw/
data/processed/
data/faiss_index/
*.md
.env
```

### `Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# System dependencies needed by faiss, torch, and other native packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (separate layer - only re-installs if
# requirements.txt changes, not on every code change, speeding up rebuilds)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Default port exposure (actual port used depends on which service runs -
# see docker-compose.yml for the real command per service)
EXPOSE 8000
EXPOSE 8501

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### `docker-compose.yml`

```yaml
services:
  api:
    build: .
    container_name: news-analyst-api
    ports:
      - "8000:8000"
    environment:
      - OLLAMA_BASE_URL=http://host.docker.internal:11434
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - ./mlruns:/app/mlruns
    command: uvicorn api.main:app --host 0.0.0.0 --port 8000

  dashboard:
    build: .
    container_name: news-analyst-dashboard
    ports:
      - "8501:8501"
    depends_on:
      - api
    environment:
      - WS_URL=ws://api:8000/ws/analyze
    command: streamlit run dashboard/app.py --server.address=0.0.0.0 --server.port=8501
```

### `requirements.txt` (final, curated version)

```
fastapi==0.141.1
uvicorn==0.32.0
websockets==13.1
websocket-client==1.9.0
pydantic==2.9.2
pydantic-settings==2.6.1
python-dotenv==1.0.1

langgraph==0.2.39

newspaper3k==0.2.8
feedparser==6.0.11
lxml_html_clean==0.4.4

transformers==4.46.2
torch==2.13.0

requests==2.34.2

sentence-transformers==3.2.1
faiss-cpu==1.9.0
numpy==1.26.4

streamlit==1.61.1
plotly==5.24.1
pandas==2.2.3

mlflow==2.17.2
```

### `dashboard/app.py` — relevant change from Part 10A

```python
# Reads WS_URL from environment (set in docker-compose.yml for container-to-
# container communication via the "api" service name), falling back to
# localhost for local (non-Docker) development - unchanged behavior from
# Part 10A when running outside Docker.
WS_URL = os.environ.get("WS_URL", "ws://127.0.0.1:8000/ws/analyze")
```

(Full file otherwise unchanged from Part 10A — see that phase's documentation for the complete `dashboard/app.py` listing.)

**How to build and run the containerized app (for future reference):**

```cmd
docker compose build
docker compose up -d
docker compose ps
```

Then, with `ollama serve` running on the Windows host:
- API: `http://localhost:8000`
- Dashboard: `http://localhost:8501`

To stop:
```cmd
docker compose down
```

---

## 6. Important Notes / Warnings for Future

- **Never `pip freeze` a shared venv directly into a project's `requirements.txt`.** This venv is shared across multiple unrelated AI projects (this News Analyst project, plus prior AutoGen/CrewAI/LangChain-based projects per project history), and a full freeze captures every package from every project — including hard version pins that can conflict with each other in ways that only surface when something (like a fresh Docker build) actually tries to resolve the complete set. The curated, hand-maintained `requirements.txt` created in this phase should be treated as the source of truth going forward for Docker builds; if new packages are added to the actual project code, add them to this curated file directly rather than re-running a full `pip freeze`.
- **When editing a large generated file (like the original 227-line freeze) to remove a specific line, verify the removal with a fresh search command afterward** — a manual Notepad edit that appears to save can sometimes not actually take effect (as happened with the first `pywin32` removal attempt here). Prefer `findstr /v` (or equivalent) for a deterministic, scriptable removal when precision matters.
- **`torch==2.13.0` pulled in ~1GB+ of unnecessary NVIDIA/CUDA packages** since this project only runs CPU inference. A worthwhile future optimization: pin torch via the CPU-only wheel index (`pip install torch --index-url https://download.pytorch.org/whl/cpu`) to significantly reduce image size and build time, without any functional change (this project never uses a GPU).
- **Ollama is intentionally NOT containerized.** The `api` container reaches the Windows host's Ollama instance via `host.docker.internal` (enabled by the `extra_hosts: host.docker.internal:host-gateway` entry in `docker-compose.yml`). **`ollama serve` must always be running on the Windows host before starting the containers**, or the Bias and Summarizer agents (which depend on Ollama) will fail inside the `api` container even though the container itself is running fine.
- **The `dashboard` service's `WS_URL` environment variable relies on Docker Compose's built-in service-name DNS resolution** — `ws://api:8000/ws/analyze` works specifically because Compose automatically makes each service reachable by its service name (`api`) from other containers on the same Compose network. This only works when both services are started via the same `docker-compose.yml` (i.e., `docker compose up`, not by running the two containers independently with plain `docker run`).
- **`mlruns/` is mounted as a volume** (`./mlruns:/app/mlruns` on the `api` service) rather than baked into the image, so MLflow run history (from Part 10B) persists on the host filesystem across container rebuilds/restarts, and remains viewable via `mlflow ui --backend-store-uri ./mlruns` on the host exactly as before — Docker doesn't change that workflow.
- **Build time (~32 minutes) is dominated by `torch` + its CUDA dependencies downloading**, not by this project's own code or the other ML packages. Subsequent builds that only change application code (not `requirements.txt`) will be much faster, since Docker's layer caching means the `pip install` layer is reused unless `requirements.txt` itself changes (this is why `requirements.txt` is copied and installed in a separate `COPY`/`RUN` step *before* `COPY . .` in the Dockerfile — a standard Docker layer-caching optimization).
- **This completes Phase 10 and the entire 10-phase Parallel Multi-Agent News Analyst project.** All 5 agents (Scraper, Sentiment, Bias, Summarizer, FactCheck), the LangGraph Orchestrator, the Merger Agent, the FastAPI/WebSocket API, the Streamlit/Plotly Dashboard, MLflow experiment tracking, and Docker containerization are all built, tested, and confirmed working end-to-end — including the full pipeline running successfully from inside Docker containers, talking to a host-run Ollama instance, exactly as designed.

---

## Phase Progress Tracker

| Phase | What | Status |
|---|---|---|
| 1 | Project Setup & Environment | ✅ DONE |
| 2 | Core Data Models & Config | ✅ DONE |
| 3 | Agent 1 - Scraper Agent | ✅ DONE |
| 4 | Agent 2 - Sentiment Agent | ✅ DONE |
| 5 | Agent 3 - Bias Detection Agent | ✅ DONE |
| 6 | Agent 4 - Summarizer Agent | ✅ DONE |
| 7 | Agent 5 - FactCheck Agent | ✅ DONE |
| 8 | Orchestrator Agent + Parallel Execution | ✅ DONE |
| 9 | Merger Agent + FastAPI + WebSocket | ✅ DONE |
| 10A | Dashboard (Plotly + Streamlit) | ✅ DONE |
| 10B | MLflow | ✅ DONE |
| 10C | Docker | ✅ DONE |

## 🎉 PROJECT COMPLETE — All 10 Phases Done
