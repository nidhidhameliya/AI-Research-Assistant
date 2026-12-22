import os
import chromadb
from chromadb.config import Settings as ChromaSettings
from functools import lru_cache
from config import get_settings
import structlog

logger = structlog.get_logger()

# Resolve persist directory relative to this file's location (backend/db/ -> vectorstore/)
_DEFAULT_PERSIST_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "vectorstore")
)


@lru_cache()
def get_chroma_client() -> chromadb.PersistentClient:
    persist_dir = os.environ.get("CHROMA_PERSIST_DIR", _DEFAULT_PERSIST_DIR)
    os.makedirs(persist_dir, exist_ok=True)
    logger.info("Using local ChromaDB (PersistentClient)", path=persist_dir)
    client = chromadb.PersistentClient(
        path=persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    return client


def get_collection():
    settings = get_settings()
    client = get_chroma_client()
    collection = client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )
    return collection


def get_all_documents_metadata() -> list[dict]:
    """Return unique source metadata for all stored documents."""
    collection = get_collection()
    results = collection.get(include=["metadatas"])
    metadatas = results.get("metadatas") or []
    seen = {}
    for meta in metadatas:
        source = meta.get("source", "unknown")
        source_type = meta.get("source_type")
        if source_type not in {"upload", "github"}:
            # Legacy GitHub entries have repo metadata; other legacy sources are uploads.
            source_type = "github" if meta.get("repo") else "upload"
        if source not in seen:
            seen[source] = {
                "source": source,
                "doc_type": meta.get("doc_type", "document"),
                "filename": meta.get("filename", source),
                "indexed_at": meta.get("indexed_at", ""),
                "source_type": source_type,
            }
        elif seen[source]["source_type"] != source_type:
            seen[source]["source_type"] = "mixed"
    return list(seen.values())


def delete_indexed_source(source: str) -> tuple[int, str]:
    """Delete all chunks matching one exact source filename from the index."""
    collection = get_collection()
    results = collection.get(where={"source": source}, include=["metadatas"])
    ids = results.get("ids") or []
    metadatas = results.get("metadatas") or []

    if not ids:
        return 0, "unknown"

    source_types = {
        "github" if metadata and (
            metadata.get("repo") or metadata.get("source_type") == "github"
        ) else "upload"
        for metadata in metadatas
    }
    source_type = next(iter(source_types)) if len(source_types) == 1 else "mixed"

    collection.delete(ids=ids)
    return len(ids), source_type


def get_total_chunks() -> int:
    collection = get_collection()
    return collection.count()
