from langchain_postgres import PGVector
from src.config.config import settings

_vector_store: PGVector | None = None

COLLECTION_NAME = "knowledge_assets"


def get_vector_store() -> PGVector:
    """Get or create the PGVector store singleton.

    langchain-postgres requires psycopg3 driver (postgresql+psycopg://).
    Auto-converts connection string if needed.
    """
    global _vector_store
    if _vector_store is None:
        conn = settings.POSTGRES_URL
        # Normalize to psycopg3 driver
        if "+asyncpg" in conn:
            conn = conn.replace("+asyncpg", "+psycopg")
        elif conn.startswith("postgresql://"):
            conn = conn.replace("postgresql://", "postgresql+psycopg://", 1)

        from src.utils.embedding import get_embedding_model
        _vector_store = PGVector(
            embeddings=get_embedding_model(),
            collection_name=COLLECTION_NAME,
            connection=conn,
            use_jsonb=True,
        )
    return _vector_store
