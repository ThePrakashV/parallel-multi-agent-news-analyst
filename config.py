"""
Central configuration for Parallel Multi-Agent News Analyst.
Loads settings from .env file using pydantic-settings.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    # Ollama Configuration
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1"

    # App Settings
    APP_NAME: str = "Parallel News Analyst"
    LOG_LEVEL: str = "INFO"
    MAX_PARALLEL_AGENTS: int = 5

    # Data Paths
    RAW_DATA_DIR: str = "data/raw"
    PROCESSED_DATA_DIR: str = "data/processed"
    FAISS_INDEX_DIR: str = "data/faiss_index"

    # FastAPI Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # MLflow Settings
    MLFLOW_TRACKING_URI: str = "./mlruns"
    MLFLOW_EXPERIMENT_NAME: str = "news_analyst_pipeline"

    # News Sources
    RSS_FEED_1: str = "http://feeds.bbci.co.uk/news/world/rss.xml"
    RSS_FEED_2: str = "https://rss.cnn.com/rss/cnn_world.rss"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    def get_rss_feeds(self) -> list[str]:
        """Returns all RSS feed URLs as a list."""
        return [self.RSS_FEED_1, self.RSS_FEED_2]


# Single shared instance - import this everywhere else in the project
settings = Settings()


# Ensure required directories exist when config is loaded
for path in [settings.RAW_DATA_DIR, settings.PROCESSED_DATA_DIR, settings.FAISS_INDEX_DIR]:
    Path(path).mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    # Quick test - run this file directly to verify config loads correctly
    print(f"App Name: {settings.APP_NAME}")
    print(f"Ollama Model: {settings.OLLAMA_MODEL}")
    print(f"Max Parallel Agents: {settings.MAX_PARALLEL_AGENTS}")
    print(f"RSS Feeds: {settings.get_rss_feeds()}")
    print("Config loaded successfully!")