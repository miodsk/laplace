import uuid
import asyncio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from pydantic import BaseModel
from langchain_core.documents import Document
from src.db.postgres import get_session
from src.db.vector import get_vector_store
from src.db.elasticsearch import index_asset, delete_asset_index, search_es

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class KnowledgeAssetCreate(BaseModel):
    title: str
    content: str
    tags: list[str] = []


class KnowledgeAssetResponse(BaseModel):
    id: str
    title: str
    content: str
    tags: list[str]
    created_at: str | None = None


@router.post("", response_model=KnowledgeAssetResponse)
async def create_asset(body: KnowledgeAssetCreate, session: AsyncSession = Depends(get_session)):
    """Create a knowledge asset and index it in PGVector + ES."""
    asset_id = str(uuid.uuid4())

    # 1. Insert into PostgreSQL (primary store)
    await session.execute(
        text("INSERT INTO knowledge_assets (id, title, content, tags) VALUES (:id, :title, :content, :tags)"),
        {"id": asset_id, "title": body.title, "content": body.content, "tags": body.tags}
    )
    await session.commit()

    # 2. Insert into PGVector (semantic index)
    doc = Document(
        page_content=f"{body.title}\n{body.content}",
        metadata={"asset_id": asset_id, "title": body.title, "tags": body.tags},
    )
    vector_store = get_vector_store()
    vector_store.add_documents([doc])

    # 3. Index in Elasticsearch (BM25 index)
    await index_asset(asset_id, body.title, body.content, body.tags)

    return KnowledgeAssetResponse(
        id=asset_id, title=body.title, content=body.content,
        tags=body.tags, created_at=None
    )


@router.get("")
async def list_assets(session: AsyncSession = Depends(get_session)):
    """List all knowledge assets."""
    result = await session.execute(
        text("SELECT id, title, content, tags, created_at FROM knowledge_assets ORDER BY created_at DESC")
    )
    rows = result.fetchall()
    return {"assets": [
        {"id": r[0], "title": r[1], "content": r[2], "tags": r[3] or [], "created_at": str(r[4]) if r[4] else None}
        for r in rows
    ]}


@router.get("/search")
async def search_assets(q: str, session: AsyncSession = Depends(get_session)):
    """Hybrid search for knowledge assets (for frontend preview)."""
    # Semantic search via PGVector
    vector_store = get_vector_store()
    semantic_docs = vector_store.similarity_search(q, k=5)
    semantic_ids = [doc.metadata.get("asset_id") for doc in semantic_docs if doc.metadata.get("asset_id")]

    # BM25 search via ES
    es_results = await search_es(q, top_k=5)
    es_ids = [r["asset_id"] for r in es_results]

    # Merge and deduplicate by id
    seen = set()
    ordered_ids = []
    for aid in semantic_ids + es_ids:
        if aid and aid not in seen:
            seen.add(aid)
            ordered_ids.append(aid)

    if not ordered_ids:
        return {"results": []}

    # Fetch full assets from PostgreSQL (top 3)
    top_ids = ordered_ids[:3]
    placeholders = ", ".join(f":id{i}" for i in range(len(top_ids)))
    params = {f"id{i}": aid for i, aid in enumerate(top_ids)}
    result = await session.execute(
        text(f"SELECT id, title, content, tags, created_at FROM knowledge_assets WHERE id IN ({placeholders})"),
        params
    )
    rows = result.fetchall()
    return {"results": [
        {"id": r[0], "title": r[1], "content": r[2], "tags": r[3] or [], "created_at": str(r[4]) if r[4] else None}
        for r in rows
    ]}


@router.get("/{asset_id}")
async def get_asset(asset_id: str, session: AsyncSession = Depends(get_session)):
    """Get a single knowledge asset."""
    result = await session.execute(
        text("SELECT id, title, content, tags, created_at FROM knowledge_assets WHERE id = :id"),
        {"id": asset_id}
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Asset not found")
    return {"id": row[0], "title": row[1], "content": row[2], "tags": row[3] or [], "created_at": str(row[4]) if row[4] else None}


@router.delete("/{asset_id}")
async def delete_asset(asset_id: str, session: AsyncSession = Depends(get_session)):
    """Delete a knowledge asset and its indexes."""
    await session.execute(text("DELETE FROM knowledge_assets WHERE id = :id"), {"id": asset_id})
    await session.commit()
    await delete_asset_index(asset_id)
    return {"deleted": asset_id}
