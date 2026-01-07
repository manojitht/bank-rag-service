from fastapi import FastAPI
from src.routes.ingest import router as ingest_router
from src.routes.query import router as query_router
import uvicorn


app = FastAPI(title="RAG App for loan verification process.", version="1.0.0")

app.include_router(ingest_router)
app.include_router(query_router)


if __name__ == "__main__":
    uvicorn.run("src.main:app", host="localhost", port=8000, reload=True)
    
