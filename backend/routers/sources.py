"""List indexed documents and remove individual sources."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from db.chroma import delete_indexed_source, get_all_documents_metadata, get_total_chunks
from db.stats_store import decrement_documents, decrement_chunks
import structlog

logger = structlog.get_logger()
router = APIRouter()


class SourceItem(BaseModel):
    source: str
    filename: str
    doc_type: str
    indexed_at: str
    source_type: str


class SourcesResponse(BaseModel):
    sources: list[SourceItem]
    total_chunks: int


class DeleteSourceRequest(BaseModel):
    source: str = Field(min_length=1)


class DeleteSourceResponse(BaseModel):
    source: str
    deleted_chunks: int


@router.get("/sources", response_model=SourcesResponse)
async def get_sources() -> SourcesResponse:
    """Return all unique indexed document sources."""
    metas = get_all_documents_metadata()
    sources = [
        SourceItem(
            source=m.get("source", ""),
            filename=m.get("filename", ""),
            doc_type=m.get("doc_type", "document"),
            indexed_at=m.get("indexed_at", ""),
            source_type=m.get("source_type", "upload"),
        )
        for m in metas
    ]
    total = get_total_chunks()
    return SourcesResponse(sources=sources, total_chunks=total)


@router.delete("/sources", response_model=DeleteSourceResponse)
async def remove_source(request: DeleteSourceRequest) -> DeleteSourceResponse:
    """Remove one exact indexed source and its chunks from the knowledge base."""
    deleted_chunks, source_type = delete_indexed_source(request.source)

    if deleted_chunks == 0:
        raise HTTPException(status_code=404, detail="Source not found")

    if source_type == "upload":
        decrement_documents()
    decrement_chunks(deleted_chunks)
    logger.info("Indexed source removed", source=request.source, chunks=deleted_chunks)
    return DeleteSourceResponse(source=request.source, deleted_chunks=deleted_chunks)
