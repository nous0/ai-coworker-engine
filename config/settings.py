from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # API Keys
    openai_api_key: str = ""
    
    # Models
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    
    # Paths
    knowledge_dir: str = "knowledge"
    memory_db_path: str = "database/memory.sqlite3"
    faiss_index_path: str = "database/rag_index.faiss"

    # thresholds etc.
    hits_k: int = 3

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()
