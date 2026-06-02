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
