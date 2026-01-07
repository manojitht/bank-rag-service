import os
from typing import List
from fastapi import APIRouter, HTTPException, Form, File, UploadFile

from src.config import settings
from src.rag.pipeline import RAGPipeline
from src.schemas.ingest import IngestedFile, IngestResponse


router = APIRouter()
pipeline = RAGPipeline()

@router.post("/ingest", response_model=IngestResponse)
async def ingest(customer_nic: str = Form(...), files: list[UploadFile] = File(...)):
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    ingested = []
    total = 0

    for f in files:
        if not f.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail=f"Only pdf files are accepted: {f.filename}")
        
        content = await f.read()
        if not content:
            raise HTTPException(status_code=400, detail=f"This file is empty: {f.filename}")
        
        save_path = os.path.join(settings.UPLOAD_DIR, f"{customer_nic}_{f.filename}")
        with open(save_path, "wb") as out:
            out.write(content)

        try:
            res = pipeline.ingest_pdf(customer_nic, save_path, f.filename)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        
        ingested.append(IngestedFile(**res))
        total += res["chunks_indexed"]

    return IngestResponse(customer_nic=customer_nic, files=ingested, total_chunks_indexed=total)

