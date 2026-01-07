import os
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from src.config import settings

def get_store(embedder: Embeddings) -> Chroma:
    os.makedirs(settings.CHROMA_DIR, exist_ok=True)
    return Chroma(
        collection_name="customer_docs",
        embedding_function=embedder,
        persist_directory=settings.CHROMA_DIR,
    )

