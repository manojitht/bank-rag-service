from fastapi import APIRouter, HTTPException

from src.rag.pipeline import RAGPipeline
from src.schemas.query import QueryRequest, QueryResponse, EvidenceChunk

router = APIRouter()
pipeline = RAGPipeline()

@router.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest):
    try:
        result = pipeline.query(req.customer_nic, req.question, req.top_k)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    return QueryResponse(
        trace_id=result["trace_id"],
        customer_nic=req.customer_nic,
        question=req.question,
        answer=result["answer"],
        llm=result["llm"],
        verification=result["verification"],
        evidence=[EvidenceChunk(**e) for e in result["evidence"]],
    )

