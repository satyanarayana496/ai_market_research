from __future__ import annotations
from functools import lru_cache
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    # LLM
    llm_provider: Literal["openai", "anthropic"] = "anthropic"
    llm_model: str = "claude-3-5-sonnet-20241022"
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")

    # Search
    tavily_api_key: str = Field(default="", alias="TAVILY_API_KEY")

    # Vector DB
    vector_store: Literal["chroma", "pinecone"] = "chroma"
    chroma_persist_dir: str = "./chroma_db"
    pinecone_api_key: str = ""
    pinecone_index: str = "market-research"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Email
    sendgrid_api_key: str = ""
    from_email: str = "research@yourdomain.com"

    # API
    api_port: int = 8000
    api_base_url: str = "http://localhost:8000"

    # Behaviour
    max_search_results: int = 8
    agent_timeout: int = 150


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
