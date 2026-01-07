from pydantic import BaseModel
from typing import List

class IngestedFile(BaseModel):
    filename: str
    pages_with_text: int
    chunks_indexed: int

class IngestResponse(BaseModel):
    customer_nic: str
    files: List[IngestedFile]
    total_chunks_indexed: int
