import asyncio
import json
from langchain.tools import tool
from langchain_core.documents import Document
from src.db.vector import get_vector_store
from src.db.elasticsearch import search_es


@tool
async def search_knowledge(query: str) -> str:
    """
    Search knowledge assets using hybrid retrieval (semantic + keyword).
    Returns top 3 relevant knowledge snippets with source citations.
    Use this when the user asks a question that might be answered by stored knowledge.
    Args:
        query: The search query.
    Returns:
        JSON string with search results.
    """
    # 1. Semantic search via PGVector (sync, run in thread pool)
    vector_store = get_vector_store()
    semantic_docs = await asyncio.to_thread(vector_store.similarity_search, query, 5)

    # 2. BM25 search via ES (async)
    es_results = await search_es(query, top_k=5)

    # 3. Merge and deduplicate by asset_id
    seen: set[str] = set()
    results: list[dict] = []

    for doc in semantic_docs:
        aid = doc.metadata.get("asset_id")
        if aid and aid not in seen:
            seen.add(aid)
            results.append({
                "assetId": aid,
                "title": doc.metadata.get("title", ""),
                "content": doc.page_content[:300],
                "source": "semantic",
            })

    for r in es_results:
        aid = r["asset_id"]
        if aid not in seen:
            seen.add(aid)
            results.append({
                "assetId": aid,
                "title": r.get("title", ""),
                "content": r.get("snippet", ""),
                "source": "keyword",
            })

    # 4. Take top 3
    top = results[:3]

    return json.dumps({"query": query, "results": top}, ensure_ascii=False)
