from fastapi import APIRouter, HTTPException, Query

from app.core.config import settings
from app.rag import chroma_store, ingest
from app.schemas.agent import RagStatusResponse

router = APIRouter()


@router.get("/status", response_model=RagStatusResponse)
def rag_status() -> RagStatusResponse:
    return RagStatusResponse(
        document_count=chroma_store.collection_count(),
        collection=settings.chroma_collection,
    )


@router.post("/ingest", response_model=RagStatusResponse)
def rag_ingest(force: bool = Query(False)) -> RagStatusResponse:
    try:
        count = ingest.ingest_knowledge(force=force)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return RagStatusResponse(
        document_count=count,
        collection=settings.chroma_collection,
    )


@router.get("/search")
def rag_search(q: str = Query(..., min_length=1), n: int = Query(4, ge=1, le=10)):
    return {"query": q, "results": chroma_store.search(q, n_results=n)}
