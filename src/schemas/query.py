from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class QueryRequest(BaseModel):
    customer_nic: str = Field(..., min_length=1)
    question: str = Field(..., min_length=3)
    top_k: Optional[int] = Field(None, ge=1, le=20)

class EvidenceChunk(BaseModel):
    chunk_id: str
    filename: str
    page: int
    score: float
    text: str

class QueryResponse(BaseModel):
    trace_id: str
    customer_nic: str
    question: str
    answer: str
    llm: Dict[str, Any]
    verification: Dict[str, Any]
    evidence: List[EvidenceChunk]

