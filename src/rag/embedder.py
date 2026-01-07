from langchain_openai import OpenAIEmbeddings
from src.config import settings

def get_embedder() -> OpenAIEmbeddings:
    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is not set and configured")
    
    return OpenAIEmbeddings(
        model=settings.OPENAI_EMBED_MODEL,
        api_key=settings.OPENAI_API_KEY,
    )
    
