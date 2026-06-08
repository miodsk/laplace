import asyncio
from langchain_postgres import PGEngine, PGVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings

collection = "sanguoyanyi"
collection2 = 'knowledge_assets'
conn = "postgresql+asyncpg://postgres:2017+Sun@localhost:5432/laplace"
embeddings = OpenAIEmbeddings(
    model="embedding-3",
    openai_api_key='c997e2d94f4848ec95fe2507de141282.DcyBHTQWestgNjZz',
    openai_api_base="https://open.bigmodel.cn/api/paas/v4",
    check_embedding_ctx_length=False,
    dimensions=1536,
    chunk_size=64,
)

engine = PGEngine.from_connection_string(url=conn)
splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)


async def init():
    """Initialize vector table and return store."""
    table_sanguoyanyi = f"vec_{collection}"
    table_knowledge_assets = f'vec_{collection2}'
    await engine.ainit_vectorstore_table(table_name=table_sanguoyanyi, vector_size=1536)
    await engine.ainit_vectorstore_table(table_name=table_knowledge_assets, vector_size=1536)
    store = await PGVectorStore.create(
        engine=engine,
        table_name=table_sanguoyanyi,
        embedding_service=embeddings,
    )
    return store


async def ingest_text(text: str, metadata: dict = None):
    store = await init()
    docs = splitter.create_documents([text], metadatas=[metadata or {}])
    await store.aadd_documents(docs)
    return len(docs)


async def ingest_file(file_path: str):
    for enc in ("utf-8", "gbk", "gb2312", "gb18030"):
        try:
            with open(file_path, "r", encoding=enc) as f:
                content = f.read()
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"无法识别文件编码: {file_path}")
    return await ingest_text(content, {"source": file_path})


asyncio.run(ingest_file('./三国演义.txt'))
