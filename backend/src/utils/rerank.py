import requests
from src.config.config import settings


def rerank(query: str, documents: list[str], top_n: int = 3) -> list[dict]:
    """Use DashScope rerank API to rerank documents by relevance.

    Args:
        query: The search query.
        documents: List of document strings to rerank.
        top_n: Number of top results to return.

    Returns:
        List of dicts with 'index', 'score' keys, sorted by relevance.
    """
    if not documents:
        return []

    resp = requests.post(
        "https://dashscope.aliyuncs.com/compatible-api/v1/reranks",
        headers={
            "Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": "qwen3-rerank",
            "query": query,
            "documents": documents,
            "top_n": min(top_n, len(documents)),
            "instruct": "Given a web search query, retrieve relevant passages that answer the query.",
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    return [
        {"index": r["index"], "score": r["relevance_score"]}
        for r in data.get("results", [])
    ]
