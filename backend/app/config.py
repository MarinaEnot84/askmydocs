from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_api_key: str = ""
    llm_model: str = "llama-3.1-8b-instant"

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dim: int = 384
    sparse_model: str = "Qdrant/bm25"

    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    collection_name: str = "docs"
    quantization: str = "scalar"   # "none" | "scalar" | "binary"

    chunk_size: int = 600
    chunk_overlap: int = 80
    top_k: int = 5
    hybrid: bool = True
    default_tenant: str = "default"

    class Config:
        env_file = ".env"

settings = Settings()