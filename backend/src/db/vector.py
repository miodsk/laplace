from langchain_postgres import PGEngine, PGVectorStore
from src.config.config import settings

DEFAULT_COLLECTION = "knowledge_assets"

_engine: PGEngine | None = None
_stores: dict[str, PGVectorStore] = {}


def get_engine() -> PGEngine:
    global _engine
    if _engine is None:
        _engine = PGEngine.from_connection_string(url=settings.ASYNC_POSTGRES_URL)
    return _engine


def vec_table_name(collection: str) -> str:
    """Vector store table name. Prefix with vec_ to avoid conflict with SQLModel tables."""
    return f"vec_{collection}"


async def get_vector_store_async(collection: str = DEFAULT_COLLECTION) -> PGVectorStore:
    """Get or create a PGVectorStore instance. Table must already exist."""
    table = vec_table_name(collection)
    if table not in _stores:
        from src.utils.embedding import get_embedding_model
        engine = get_engine()
        _stores[table] = await PGVectorStore.create(
            engine=engine,
            table_name=table,
            embedding_service=get_embedding_model(),
        )
    return _stores[table]


def list_collections() -> list[str]:
    return list(_stores.keys())
