import json
from langchain.tools import tool
from src.db.vector import get_vector_store_async, DEFAULT_COLLECTION
from src.db.elasticsearch import search_es
from src.utils.rerank import rerank as dashscope_rerank


@tool
async def search_knowledge(query: str, collection: str = DEFAULT_COLLECTION) -> str:
    """
    Search knowledge assets using hybrid retrieval (semantic + keyword) with reranking.
    Returns top 3 relevant knowledge snippets with source citations.
    Use this when the user asks a question that might be answered by stored knowledge.
    Args:
        query: The search query.
        collection: Which collection to search in. Default is "knowledge_assets".
                   Also available: "sanguoyanyi" (三国演义文档).
    Returns:
        JSON string with search results.
    """
    # 1. Semantic search via PGVectorStore (async)
    vector_store = await get_vector_store_async(collection)
    semantic_docs = await vector_store.asimilarity_search(query, k=10)

    # 2. BM25 search via ES (async)
    es_results = await search_es(query, top_k=10)

    # 3. Merge and deduplicate by asset_id
    seen: set[str] = set()
    candidates: list[dict] = []

    for doc in semantic_docs:
        aid = doc.metadata.get("asset_id") or doc.metadata.get("source", doc.page_content[:50])
        if aid and aid not in seen:
            seen.add(aid)
            candidates.append({
                "assetId": aid,
                "title": doc.metadata.get("title", doc.metadata.get("source", "")),
                "content": doc.page_content,
                "source": "semantic",
            })

    for r in es_results:
        aid = r["asset_id"]
        if aid not in seen:
            seen.add(aid)
            candidates.append({
                "assetId": aid,
                "title": r.get("title", ""),
                "content": r.get("snippet", ""),
                "source": "keyword",
            })

    # 4. Rerank with DashScope
    if candidates:
        docs_text = [f"{c['title']}\n{c['content']}" for c in candidates]
        try:
            reranked = dashscope_rerank(query, docs_text, top_n=5)
            top = []
            for r in reranked:
                item = candidates[r["index"]]
                item["score"] = round(r["score"], 4)
                top.append(item)
        except Exception:
            top = candidates[:3]
    else:
        top = []

    return json.dumps({"query": query, "collection": collection, "results": top}, ensure_ascii=False)
