from fastapi import FastAPI
from contextlib import asynccontextmanager
from src.graph.workflow import builder
from src.config import settings
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres import AsyncPostgresStore
from langchain_openai import OpenAIEmbeddings
from ag_ui_langgraph import add_langgraph_fastapi_endpoint
from copilotkit import LangGraphAGUIAgent
from fastapi.middleware.cors import CORSMiddleware
from src.db.postgres import engine
from sqlmodel import SQLModel, Field
from src.models import User, KnowledgeAsset, Document, KnowledgeCollection
from src.config.config import settings
from neomodel import get_config
from src.neo4j_models.first import User, Product
from src.modules.user.router import router as thread_router
from src.modules.agent.router import router as agent_router
from src.modules.knowledge.router import router as knowledge_router
from src.modules.documents.router import router as documents_router
from src.db.elasticsearch import ensure_es_index, close_es

config = get_config()


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 服务器正在启动...")
    async with engine.begin() as conn:
        print("初始化表中")
        await conn.run_sync(SQLModel.metadata.create_all)
        print("初始化表完成")
    try:
        await ensure_es_index()
    except Exception as e:
        print(f"⚠️ Elasticsearch 连接失败，跳过初始化: {e}")
    config.database_url = settings.NEO4J_URI

    # 智谱 Embedding3
    embeddings = OpenAIEmbeddings(
        model="embedding-3",
        openai_api_key=settings.ZHIPU_API_KEY,
        openai_api_base="https://open.bigmodel.cn/api/paas/v4",
        check_embedding_ctx_length=False,
        dimensions=1536,
    )

    async with AsyncPostgresSaver.from_conn_string(settings.POSTGRES_URL) as checkpointer:
        await checkpointer.setup()
        async with AsyncPostgresStore.from_conn_string(
            settings.POSTGRES_URL,
            index={"dims": 1536, "embed": embeddings},
        ) as store:
            await store.setup()
            app.state.graph = builder.compile(
                checkpointer=checkpointer,
                store=store,
            )

            add_langgraph_fastapi_endpoint(
                app=app,
                agent=LangGraphAGUIAgent(
                    name="sakiko",
                    description="一个基于 LangGraph 的 AI 助手",
                    graph=app.state.graph,
                ),
                path="/ai",
            )
            print("✅ Graph compiled and endpoint added")
            yield
    try:
        await close_es()
    except Exception:
        pass
    print("🛑 服务器正在关闭，数据库连接池已释放")


app = FastAPI(lifespan=lifespan)
app.include_router(thread_router)
app.include_router(agent_router)
app.include_router(knowledge_router)
app.include_router(documents_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有源
    allow_credentials=False,  # 必须为 False（因为 origin 是 "*"）
    allow_methods=["*"],  # 允许所有 HTTP 方法
    allow_headers=["*"],  # 允许所有请求头
)
