from typing import List, Dict, Any
from langchain_community.vectorstores import Chroma
from src.config import settings

def retrieve(store: Chroma, customer_nic, question: str, top_k: int | None = None) -> List[Dict[str, Any]]:
    k = top_k or settings.TOP_K

    results = store.similarity_search_with_score(question, k=k, filter={"customer_nic": customer_nic},)

    evidence = []
    for doc, score in results:
        md = doc.metadata or {}
        evidence.append({
            "chunk_id": md.get("chunk_id"),
            "filename": md.get("filename"),
            "page": md.get("page"),
            "score": float(score),
            "text": doc.page_content,
        })
    return evidence

