from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/codelens"
    database_sync_url: str = "postgresql://postgres:postgres@localhost:5432/codelens"
    redis_url: str = "redis://localhost:6379/0"
    github_token: Optional[str] = None
    embedding_provider: str = "huggingface"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_device: str = "cpu"
    embedding_dimension: int = 384
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "codellama"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    reranker_device: str = "cpu"
    max_repo_size_mb: int = 500
    max_file_size_kb: int = 500
    log_level: str = "INFO"
    debug: bool = False
    secret_key: str = "change-me"
    worker_concurrency: int = 2
    job_timeout_seconds: int = 3600
    tmp_repos_dir: str = "/tmp/codelens_repos"
    top_k_vector: int = 20
    top_k_lexical: int = 20
    top_k_rerank: int = 8

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

@lru_cache
def get_settings() -> Settings:
    return Settings()
