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
    """Create the ES index with IK Chinese analyzer if it doesn't exist."""
    es = await get_es()
    if not await es.indices.exists(index=ES_INDEX):
        await es.indices.create(
            index=ES_INDEX,
            body={
                "settings": {
                    "analysis": {
                        "analyzer": {
                            "ik_analyzer": {
                                "type": "custom",
                                "tokenizer": "ik_max_word"
                            }
                        }
                    }
                },
                "mappings": {
                    "properties": {
                        "title": {"type": "text", "analyzer": "ik_max_word", "search_analyzer": "ik_smart"},
                        "content": {"type": "text", "analyzer": "ik_max_word", "search_analyzer": "ik_smart"},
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
