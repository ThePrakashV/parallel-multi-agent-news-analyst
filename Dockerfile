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