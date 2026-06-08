import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from pydantic import BaseModel
from langchain_core.documents import Document
from src.db.postgres import get_session
from src.db.vector import get_vector_store_async, DEFAULT_COLLECTION
from src.db.elasticsearch import index_asset, delete_asset_index, search_es

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class KnowledgeAssetCreate(BaseModel):
    title: str
    content: str
    tags: list[str] = []
    collection: str = DEFAULT_COLLECTION


class KnowledgeAssetResponse(BaseModel):
    id: str
    title: str
    content: str
    tags: list[str]
    collection: str
    created_at: str | None = None


@router.post("", response_model=KnowledgeAssetResponse)
async def create_asset(body: KnowledgeAssetCreate, session: AsyncSession = Depends(get_session)):
    """Create a knowledge asset and index it in PGVector + ES."""
    asset_id = str(uuid.uuid4())

    await session.execute(
        text("INSERT INTO knowledge_assets (id, title, content, tags, collection) VALUES (:id, :title, :content, :tags, :collection)"),
        {"id": asset_id, "title": body.title, "content": body.content, "tags": body.tags, "collection": body.collection}
    )
    await session.commit()

    doc = Document(
        page_content=f"{body.title}\n{body.content}",
        metadata={"asset_id": asset_id, "title": body.title, "tags": body.tags},
    )
    vector_store = await get_vector_store_async(body.collection)
    await vector_store.aadd_documents([doc])

    await index_asset(asset_id, body.title, body.content, body.tags)

    return KnowledgeAssetResponse(
        id=asset_id, title=body.title, content=body.content,
        tags=body.tags, collection=body.collection, created_at=None
    )


@router.get("")
async def list_assets(collection: str | None = None, session: AsyncSession = Depends(get_session)):
    """List all knowledge assets, optionally filtered by collection."""
    if collection:
        result = await session.execute(
            text("SELECT id, title, content, tags, collection, created_at FROM knowledge_assets WHERE collection = :coll ORDER BY created_at DESC"),
            {"coll": collection}
        )
    else:
        result = await session.execute(
            text("SELECT id, title, content, tags, collection, created_at FROM knowledge_assets ORDER BY created_at DESC")
        )
    rows = result.fetchall()
    return {"assets": [
        {"id": r[0], "title": r[1], "content": r[2], "tags": r[3] or [], "collection": r[4] or DEFAULT_COLLECTION, "created_at": str(r[5]) if r[5] else None}
        for r in rows
    ]}


@router.get("/collections")
async def list_collections(session: AsyncSession = Depends(get_session)):
    """List all collections."""
    result = await session.execute(text("SELECT name FROM knowledge_collections ORDER BY name"))
    collections = [r[0] for r in result.fetchall()]

    result = await session.execute(text("SELECT DISTINCT collection FROM knowledge_assets ORDER BY collection"))
    asset_collections = [r[0] for r in result.fetchall() if r[0]]

    merged = list(dict.fromkeys(collections + asset_collections))
    if not merged:
        merged = [DEFAULT_COLLECTION]
    return {"collections": merged}


@router.post("/collections")
async def create_collection(body: dict, session: AsyncSession = Depends(get_session)):
    """Create a new collection."""
    name = body.get("name", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Collection name is required")
    await session.execute(
        text("INSERT INTO knowledge_collections (name) VALUES (:name) ON CONFLICT (name) DO NOTHING"),
        {"name": name}
    )
    await session.commit()
    return {"name": name}


@router.delete("/collections/{name}")
async def delete_collection(name: str, session: AsyncSession = Depends(get_session)):
    """Delete a collection (does not delete assets)."""
    await session.execute(text("DELETE FROM knowledge_collections WHERE name = :name"), {"name": name})
    await session.commit()
    return {"deleted": name}


@router.get("/search")
async def search_assets(q: str, collection: str | None = None, session: AsyncSession = Depends(get_session)):
    """Hybrid search for knowledge assets."""
    coll = collection or DEFAULT_COLLECTION
    vector_store = await get_vector_store_async(coll)
    semantic_docs = await vector_store.asimilarity_search(q, k=5)
    semantic_ids = [doc.metadata.get("asset_id") for doc in semantic_docs if doc.metadata.get("asset_id")]

    es_results = await search_es(q, top_k=5)
    es_ids = [r["asset_id"] for r in es_results]

    seen = set()
    ordered_ids = []
    for aid in semantic_ids + es_ids:
        if aid and aid not in seen:
            seen.add(aid)
            ordered_ids.append(aid)

    if not ordered_ids:
        return {"results": []}

    top_ids = ordered_ids[:3]
    placeholders = ", ".join(f":id{i}" for i in range(len(top_ids)))
    params = {f"id{i}": aid for i, aid in enumerate(top_ids)}
    result = await session.execute(
        text(f"SELECT id, title, content, tags, collection, created_at FROM knowledge_assets WHERE id IN ({placeholders})"),
        params
    )
    rows = result.fetchall()
    return {"results": [
        {"id": r[0], "title": r[1], "content": r[2], "tags": r[3] or [], "collection": r[4] or DEFAULT_COLLECTION, "created_at": str(r[5]) if r[5] else None}
        for r in rows
    ]}


@router.get("/{asset_id}")
async def get_asset(asset_id: str, session: AsyncSession = Depends(get_session)):
    """Get a single knowledge asset."""
    result = await session.execute(
        text("SELECT id, title, content, tags, collection, created_at FROM knowledge_assets WHERE id = :id"),
        {"id": asset_id}
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Asset not found")
    return {"id": row[0], "title": row[1], "content": row[2], "tags": row[3] or [], "collection": row[4] or DEFAULT_COLLECTION, "created_at": str(row[5]) if row[5] else None}


@router.delete("/{asset_id}")
async def delete_asset(asset_id: str, session: AsyncSession = Depends(get_session)):
    """Delete a knowledge asset and its indexes."""
    await session.execute(text("DELETE FROM knowledge_assets WHERE id = :id"), {"id": asset_id})
    await session.commit()
    await delete_asset_index(asset_id)
    return {"deleted": asset_id}
