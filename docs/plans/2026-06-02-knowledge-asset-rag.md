# Knowledge Asset RAG Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Knowledge Asset Q&A Workbench — users manage knowledge assets, Agent retrieves them via hybrid search (ES + pgvector) and answers questions with citations.

**Architecture:** Knowledge assets are stored in PostgreSQL (primary). Semantic search uses `langchain-postgres` PGVector (auto-managed tables + HNSW index). BM25 search uses Elasticsearch. A LangGraph tool exposes hybrid search to the Agent via `content_and_artifact` pattern. Frontend adds a `/knowledge` page for CRUD and displays Agent search traces.

**Tech Stack:** `langchain-postgres` PGVector, Elasticsearch 9.x, 智谱 Embedding3 (1536 dims), FastAPI, LangGraph `create_agent`, React + shadcn, Zustand

---

## Task 1: PostgreSQL Knowledge Asset Table

**Files:**
- Create: `backend/src/models/knowledge.py`
- Modify: `backend/src/models/__init__.py`

**Step 1: Create the SQLModel**

```python
# backend/src/models/knowledge.py
from datetime import datetime
from sqlmodel import SQLModel, Field, Column
from sqlalchemy import Text, DateTime, func
from sqlalchemy.dialects.postgresql import ARRAY
import uuid


class KnowledgeAsset(SQLModel, table=True):
    __tablename__ = "knowledge_assets"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    title: str = Field(max_length=500, index=True)
    content: str = Field(sa_column=Column(Text, nullable=False))
    tags: list[str] = Field(default_factory=list, sa_column=Column(ARRAY(Text)))
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    )
```

**Step 2: Export from `__init__.py`**

Add `from .knowledge import KnowledgeAsset` to `backend/src/models/__init__.py`.

---

## Task 2: PGVector Store (langchain-postgres)

**Files:**
- Create: `backend/src/db/vector.py`
- Modify: `backend/pyproject.toml`

**Step 1: Add dependency**

Add to `pyproject.toml` dependencies:
```
"langchain-postgres>=0.0.16",
"psycopg[binary]>=3.1.0",
```

Run: `cd backend && uv add langchain-postgres "psycopg[binary]"`

**Step 2: Create PGVector store singleton**

```python
# backend/src/db/vector.py
from langchain_postgres import PGVector
from src.config.config import settings

_vector_store: PGVector | None = None

# Collection name for knowledge assets
COLLECTION_NAME = "knowledge_assets"


def get_vector_store() -> PGVector:
    """Get or create the PGVector store singleton.

    Uses psycopg3 driver (postgresql+psycopg://).
    PGVector auto-creates the embeddings table and HNSW index.
    """
    global _vector_store
    if _vector_store is None:
        # langchain-postgres requires psycopg3 connection string
        # Convert asyncpg URL to psycopg format if needed
        conn = settings.POSTGRES_URL.replace("postgresql+asyncpg://", "postgresql+psycopg://")
        if not conn.startswith("postgresql+psycopg://"):
            conn = conn.replace("postgresql://", "postgresql+psycopg://")

        from src.utils.embedding import get_embedding_model
        _vector_store = PGVector(
            embeddings=get_embedding_model(),
            collection_name=COLLECTION_NAME,
            connection=conn,
            use_jsonb=True,
        )
    return _vector_store
```

**Key facts from LangChain docs:**
- `PGVector` auto-creates tables (`langchain_pg_embedding`, `langchain_pg_collection`) and HNSW indexes
- Connection string **must** use `postgresql+psycopg://` (psycopg3 driver)
- `use_jsonb=True` stores metadata as JSONB (more efficient)
- `similarity_search(query, k=3)` returns `list[Document]`
- `as_retriever()` converts to Retriever for chain integration
- `add_documents(list[Document])` handles embedding + insert in one call

**Step 3: Verify connection format**

Check `backend/.env` — if `POSTGRES_URL` uses `postgresql+asyncpg://`, the code above auto-converts it. If it uses `postgresql://`, it also converts. The critical requirement is that `psycopg` (psycopg3) is installed.

---

## Task 3: Elasticsearch Index

**Files:**
- Create: `backend/src/db/elasticsearch.py`
- Modify: `backend/src/config/config.py`

**Step 1: Add config**

Add to `backend/src/config/config.py`:
```python
ELASTICSEARCH_URL: str = "http://localhost:9200"
```

**Step 2: Create ES client and index management**

```python
# backend/src/db/elasticsearch.py
from elasticsearch import AsyncElasticsearch
from src.config.config import settings

ES_INDEX = "knowledge_assets"

es_client: AsyncElasticsearch | None = None


async def get_es() -> AsyncElasticsearch:
    global es_client
    if es_client is None:
        es_client = AsyncElasticsearch(hosts=[settings.ELASTICSEARCH_URL])
    return es_client


async def close_es():
    """Close ES client. Call in FastAPI lifespan shutdown."""
    global es_client
    if es_client:
        await es_client.close()
        es_client = None


async def ensure_es_index():
    """Create the ES index if it doesn't exist."""
    es = await get_es()
    if not await es.indices.exists(index=ES_INDEX):
        await es.indices.create(
            index=ES_INDEX,
            body={
                "mappings": {
                    "properties": {
                        "title": {"type": "text", "analyzer": "standard"},
                        "content": {"type": "text", "analyzer": "standard"},
                        "tags": {"type": "keyword"},
                    }
                }
            }
        )


async def index_asset(asset_id: str, title: str, content: str, tags: list[str]):
    """Index a knowledge asset in ES."""
    es = await get_es()
    await es.index(
        index=ES_INDEX,
        id=asset_id,
        document={"title": title, "content": content, "tags": tags},
    )


async def delete_asset_index(asset_id: str):
    """Remove asset from ES index."""
    es = await get_es()
    await es.delete(index=ES_INDEX, id=asset_id, ignore=[404])


async def search_es(query: str, top_k: int = 5) -> list[dict]:
    """BM25 search in ES."""
    es = await get_es()
    result = await es.search(
        index=ES_INDEX,
        body={
            "query": {
                "multi_match": {
                    "query": query,
                    "fields": ["title^3", "content", "tags^2"],
                }
            },
            "size": top_k,
        }
    )
    hits = result["hits"]["hits"]
    return [
        {
            "asset_id": hit["_id"],
            "score": hit["_score"],
            "title": hit["_source"].get("title", ""),
            "snippet": hit["_source"].get("content", "")[:200],
        }
        for hit in hits
    ]
```

---

## Task 4: Embedding Model (shared singleton)

**Files:**
- Create: `backend/src/utils/embedding.py`

**Step 1: Create embedding helper**

```python
# backend/src/utils/embedding.py
from langchain_openai import OpenAIEmbeddings
from src.config.config import settings

_embedding_model: OpenAIEmbeddings | None = None


def get_embedding_model() -> OpenAIEmbeddings:
    """Shared embedding model singleton. Used by PGVector and standalone embed calls."""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = OpenAIEmbeddings(
            model="embedding-3",
            openai_api_key=settings.ZHIPU_API_KEY,
            openai_api_base="https://open.bigmodel.cn/api/paas/v4",
            check_embedding_ctx_length=False,
            dimensions=1536,
        )
    return _embedding_model
```

**Note:** This is used by both PGVector (for indexing) and the hybrid search tool (for query embedding before ES search). PGVector's `similarity_search` handles embedding internally, but the ES path needs standalone embedding.

---

## Task 5: Knowledge Asset CRUD API

**Files:**
- Create: `backend/src/modules/knowledge/__init__.py`
- Create: `backend/src/modules/knowledge/router.py`
- Modify: `backend/src/main.py`

**Step 1: Create the router**

```python
# backend/src/modules/knowledge/router.py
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
from src.utils.embedding import get_embedding_model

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

    # Fetch full assets from PostgreSQL (top 3)
    if not ordered_ids:
        return {"results": []}
    placeholders = ", ".join(f":id{i}" for i in range(len(ordered_ids[:3])))
    params = {f"id{i}": aid for i, aid in enumerate(ordered_ids[:3])}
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
    # Note: PGVector deletion requires knowing the document ID in langchain_pg_embedding.
    # For simplicity, orphaned embeddings are tolerated. Full cleanup can be added later.
    return {"deleted": asset_id}
```

**Step 2: Register router in `main.py`**

```python
from src.modules.knowledge.router import router as knowledge_router
app.include_router(knowledge_router)
```

**Step 3: Ensure tables and indexes on startup**

Add to `main.py` lifespan:
```python
from sqlmodel import SQLModel
from src.models import KnowledgeAsset
from src.db.elasticsearch import ensure_es_index, close_es

# In lifespan, before yield:
async with engine.begin() as conn:
    await conn.run_sync(SQLModel.metadata.create_all)
await ensure_es_index()

# After yield (shutdown):
await close_es()
```

**Note:** PGVector tables are auto-created by `PGVector` on first use. No manual table creation needed.

---

## Task 6: Hybrid Search Tool (RAG) — content_and_artifact pattern

**Files:**
- Create: `backend/src/graph/tools/knowledge_search.py`
- Modify: `backend/src/graph/tools/__init__.py`
- Modify: `backend/src/utils/prompt.py`

**Step 1: Create the hybrid search tool**

Uses LangChain's `@tool(response_format="content_and_artifact")` pattern:
- Returns `(serialized_string, raw_documents)` tuple
- `serialized_string` — consumed by the Agent as context
- `raw_documents` — available for frontend trace display

```python
# backend/src/graph/tools/knowledge_search.py
import asyncio
from langchain.tools import tool
from langchain_core.documents import Document
from src.db.vector import get_vector_store
from src.db.elasticsearch import search_es
from src.utils.embedding import get_embedding_model


@tool(response_format="content_and_artifact")
def search_knowledge(query: str) -> tuple[str, list[Document]]:
    """
    Search knowledge assets using hybrid retrieval (semantic + keyword).
    Returns top 3 relevant knowledge snippets with source citations.
    Use this when the user asks a question that might be answered by stored knowledge.
    Args:
        query: The search query.
    Returns:
        Tuple of (serialized results string, list of Document objects).
    """
    # 1. Semantic search via PGVector (sync — langchain-postgres)
    vector_store = get_vector_store()
    semantic_docs = vector_store.similarity_search(query, k=5)

    # 2. BM25 search via ES (async, run in sync wrapper)
    es_results = asyncio.get_event_loop().run_until_complete(search_es(query, top_k=5))

    # 3. Merge and deduplicate by asset_id
    seen = set()
    merged_docs: list[Document] = []

    # Semantic results first (higher priority)
    for doc in semantic_docs:
        aid = doc.metadata.get("asset_id")
        if aid and aid not in seen:
            seen.add(aid)
            doc.metadata["source"] = "semantic"
            merged_docs.append(doc)

    # ES results
    for r in es_results:
        aid = r["asset_id"]
        if aid not in seen:
            seen.add(aid)
            merged_docs.append(Document(
                page_content=r.get("snippet", ""),
                metadata={"asset_id": aid, "title": r.get("title", ""), "source": "keyword", "score": r.get("score", 0)},
            ))

    # 4. Take top 3
    top = merged_docs[:3]

    # 5. Serialize for Agent consumption
    serialized = "\n\n".join(
        f"[来源: {doc.metadata.get('title', '未知')}]\n{doc.page_content}"
        for doc in top
    )

    return serialized, top
```

**Important:** `PGVector.similarity_search()` is **synchronous** (not async). This is compatible with LangChain's `@tool` decorator which expects sync functions. No async/sync conflict.

**Step 2: Register the tool**

```python
# backend/src/graph/tools/__init__.py
from .knowledge_search import search_knowledge
# Append to existing tools list:
tools = [..., search_knowledge]
```

**Step 3: Add prompt guidance**

```python
# backend/src/utils/prompt.py — add to KNOWLEDGE section
KNOWLEDGE = """知识检索规则：
1. 当用户提问可能涉及知识库内容时，使用 search_knowledge 检索
2. 回答时必须引用来源，使用 [来源: 标题] 格式
3. 如果检索结果不相关，如实告知用户"""
```

Update `build_prompt`:
```python
if has("search_knowledge"):
    parts.append(KNOWLEDGE)
```

---

## Task 7: Frontend — Knowledge Asset Page

**Files:**
- Create: `react/src/pages/Knowledge.tsx`
- Modify: `react/src/router.tsx`
- Modify: `react/src/RootLayout.tsx`

**Step 1: Create the Knowledge page component**

Structure:
- Search bar at top (calls `GET /knowledge/search?q=...`)
- "Add Asset" button → opens a form dialog
- Asset list (Card grid) showing title, tags, created_at
- Each card expandable to show content
- Search results show match source badge (semantic/keyword)

**Step 2: Add route**

```tsx
// react/src/router.tsx
{ path: 'knowledge', Component: Knowledge }
```

**Step 3: Add nav item**

```tsx
// react/src/RootLayout.tsx — NAV_ITEMS
{to: "/knowledge", icon: BookMarked, label: "Knowledge"}
```

---

## Task 8: Frontend — Add Asset Form

**Files:**
- Modify: `react/src/pages/Knowledge.tsx`

**Step 1: Create form component within Knowledge page**

Fields:
- Title (text input)
- Content (textarea)
- Tags (comma-separated input, parsed to array on submit)

Submit to `POST /knowledge`. On success, refresh list.

---

## Task 9: Frontend — Agent Trace Display

**Files:**
- Modify: `react/src/pages/Home.tsx`
- Create: `react/src/components/copilotkit/KnowledgeSearchResults.tsx`

**Step 1: Add `useRenderTool` for `search_knowledge`**

```tsx
useRenderTool({
    name: "search_knowledge",
    agentId: "sakiko",
    parameters: z.object({
        query: z.string(),
    }),
    render: ({parameters, status, result}) => {
        if (status === "inProgress") return <div className="text-sm text-muted-foreground">正在检索知识库...</div>;
        if (status === "complete") {
            try {
                const data = JSON.parse(result);
                return <KnowledgeSearchResults results={data.results} />;
            } catch { /* empty */ }
        }
        return null;
    },
});
```

**Step 2: Create `KnowledgeSearchResults` component**

Show each result with: title, snippet, score badge, source badge (semantic/keyword), tags.

---

## Task 10: Verification

**Step 1: Install dependencies**

```bash
cd backend
uv add langchain-postgres "psycopg[binary]"
```

**Step 2: Verify `.env` has correct POSTGRES_URL**

The URL must be convertible to `postgresql+psycopg://`. If it's `postgresql+asyncpg://...`, the code auto-converts.

**Step 3: Start services**

```bash
# Terminal 1: Backend
cd backend && uvicorn src.main:app --reload

# Terminal 2: Frontend
cd react && npm run dev

# Terminal 3: Express (if not running)
cd express && npm run dev
```

**Step 4: Test CRUD**

```bash
# Create asset
curl -X POST http://localhost:8000/knowledge \
  -H "Content-Type: application/json" \
  -d '{"title":"LangGraph介绍","content":"LangGraph是一个用于构建有状态、多参与者AI应用的框架","tags":["AI","langgraph"]}'

# List assets
curl http://localhost:8000/knowledge

# Search assets
curl "http://localhost:8000/knowledge/search?q=LangGraph"
```

**Step 5: Test RAG flow**

1. Add 2-3 knowledge assets via the UI (`/knowledge`)
2. Go to Home (`/`), ask the Agent: "介绍一下LangGraph"
3. Verify Agent calls `search_knowledge` tool
4. Verify Agent response includes `[来源: ...]` citations
5. Verify trace UI shows search results with source badges

---

## Dependencies Summary

**Backend — add to `pyproject.toml`:**
- `langchain-postgres>=0.0.16` — PGVector integration (replaces manual pgvector)
- `psycopg[binary]>=3.1.0` — psycopg3 driver (required by langchain-postgres)
- `elasticsearch>=9.4.0` ✅ already installed

**Backend — remove from plan:**
- ~~`pgvector`~~ — not needed, `langchain-postgres` bundles it

**Frontend — no new deps needed:**
- shadcn: Card, Button, Badge, Dialog ✅
- zustand, zod ✅

**Infrastructure:**
- PostgreSQL with `vector` extension enabled
- Elasticsearch 9.x running
