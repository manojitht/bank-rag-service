from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-40-mini"
    OPENAI_EMBED_MODEL: str = "text-embedding-3-large"

    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 150

    TOP_K: int = 6

    UPLOAD_DIR: str = "data/uploads"
    CHROMA_DIR: str = "data/chroma"
    AUDIT_LOG_PATH: str = "loga/audit.jsonl"

settings = Settings()