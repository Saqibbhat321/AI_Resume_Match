"""Application settings.

All settings have sensible defaults so the project runs out of the box with no
.env file. Override any of them via environment variables or a local .env.
The OpenAI key is optional: when it is absent, the LLM feature falls back to a
deterministic rule-based version, so the app always works.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration loaded from env / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI Resume & Job Match Assistant"
    app_version: str = "1.0.0"

    # SQLite keeps local setup to zero. Swap for Postgres in production by
    # changing this URL only.
    database_url: str = "sqlite:///./app.db"

    # Sentence-transformers model used to embed text for semantic search.
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Where the FAISS index is persisted on disk.
    faiss_index_path: str = "data/jobs.index"

    # Optional LLM configuration (OpenAI-compatible). Leave the key empty to use
    # the rule-based fallback. Works with OpenAI or any compatible provider such
    # as xAI Grok — just set the base URL and model accordingly.
    #   OpenAI:  base_url = "" (default),            model = "gpt-4o-mini"
    #   Grok:    base_url = "https://api.x.ai/v1",   model = "grok-4.3"
    openai_api_key: str = ""
    openai_base_url: str = ""
    openai_model: str = "gpt-4o-mini"

    @property
    def llm_enabled(self) -> bool:
        """True when an OpenAI key is configured."""
        return bool(self.openai_api_key.strip())


settings = Settings()
