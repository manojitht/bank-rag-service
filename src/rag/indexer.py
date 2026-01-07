import hashlib
from typing import List, Dict, Any
from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma


def stable_id(*parts: str) -> str:
    raw = "||".join(parts).encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()[:24]

def index_documents(store: Chroma, customer_nic: str, docs: List[Document]) -> Dict[str, Any]:
    ids = []

    for i, d in enumerate(docs):
        filename = d.metadata.get("filename", "unknown")
        page = str(d.metadata.get("page", 0))

        chunk_id = stable_id(customer_nic, filename, page, str(i))
        d.metadata["chunk_id"] = chunk_id
        d.metadata["chunk_index"] = i
        d.metadata["customer_nic"] = customer_nic

        ids.append(chunk_id)
    
    store.add_documents(docs, ids=ids)
    return {"chunks_indexed": len(docs)}


