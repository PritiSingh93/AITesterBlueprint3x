from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import ingest, query

app = FastAPI(title="RAG Test Case Generator API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "https://rag-testcase-frontend.vercel.app",
        "https://rag-testcase-generator.vercel.app",
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(ingest.router)
app.include_router(query.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
