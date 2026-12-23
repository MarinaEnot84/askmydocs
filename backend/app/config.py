from pathlib import Path
from pydantic_settings import BaseSettings

# .../AskMyDocs — на 3 уровня выше config.py
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = "ollama"
    llm_model: str = "qwen2.5:7b"

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dim: int = 384
    sparse_model: str = "Qdrant/bm25"

    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    collection_name: str = "docs"
    quantization: str = "scalar"

    chunk_size: int = 600
    chunk_overlap: int = 80
    top_k: int = 5
    hybrid: bool = True
    default_tenant: str = "default"

    memory_summarize: bool = False
    history_retrieval: bool = False
    history_top_k: int = 3
    memory_window: int = 8

    class Config:
        env_file = BASE_DIR / ".env"
        env_file_encoding = "utf-8"


settings = Settings()