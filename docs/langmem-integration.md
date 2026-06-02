# LangMem 集成文档

## 概述

LangMem 是 LangChain 官方的记忆库，用于让 AI Agent 在对话中自动提取、存储和检索长期记忆。

## 架构

```
用户对话
    ↓
agent_node
    ├─→ Hot Path: Agent 主动调用工具
    │   ├─→ manage_memory (保存/更新/删除记忆)
    │   └─→ search_memory (搜索历史记忆)
    │
    └─→ Background: 自动提取记忆
        └─→ create_memory_store_manager (对话后自动提取关键信息)
```

## 安装

### 1. Python 依赖

```bash
pip install langmem
```

或在 `pyproject.toml` 中添加：

```toml
dependencies = [
    "langmem>=0.0.30",
    # ... 其他依赖
]
```

### 2. PostgreSQL 扩展

需要安装 `pgvector` 扩展用于向量搜索：

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

## 配置

### 1. 环境变量 (.env)

```env
ZHIPU_API_KEY=你的智谱API Key
```

### 2. 配置文件 (config.py)

```python
class Settings(BaseSettings):
    ZHIPU_API_KEY: str
    # ... 其他配置
```

## 代码实现

### 1. workflow.py - 简化图定义

```python
from langgraph.graph import END, START, StateGraph

from src.graph.state import MessagesState
from src.graph.nodes.agentNode import agent_node

builder = StateGraph(MessagesState)
builder.add_node('agent', agent_node)
builder.add_edge(START, 'agent')
builder.add_edge('agent', END)
```

### 2. main.py - 初始化 Store

```python
from langgraph.store.postgres import AsyncPostgresStore
from langchain_openai import OpenAIEmbeddings

# 智谱 Embedding3（OpenAI 兼容接口）
embeddings = OpenAIEmbeddings(
    model="embedding-3",
    openai_api_key=settings.ZHIPU_API_KEY,
    openai_api_base="https://open.bigmodel.cn/api/paas/v4",
    check_embedding_ctx_length=False,
    dimensions=1536,
)

async with AsyncPostgresStore.from_conn_string(
    settings.POSTGRES_URL,
    index={"dims": 1536, "embed": embeddings},
) as store:
    await store.setup()  # 创建表和索引
    app.state.graph = builder.compile(
        checkpointer=checkpointer,
        store=store,
    )
```

### 3. agentNode.py - 集成 Hot Path + Background

```python
from langmem import (
    create_manage_memory_tool,
    create_search_memory_tool,
    create_memory_store_manager,
)

# Hot Path 工具（Agent 主动调用）
memory_manage_tool = create_manage_memory_tool(namespace=("memories",))
memory_search_tool = create_search_memory_tool(namespace=("memories",))

# Background 记忆管理器（自动提取）
memory_manager = create_memory_store_manager(
    llm,  # 使用已有的 LLM 实例
    namespace=("memories",),
)

# 合并所有工具
all_tools = [*tools, memory_manage_tool, memory_search_tool]

agent = create_agent(
    model=llm,
    tools=all_tools,
    system_prompt=SystemMessage(content="""你是一个有帮助的助手，同时负责管理用户记忆。

记忆规则：
1. 当用户提到个人信息（姓名、偏好、习惯、重要事项）时，使用 manage_memory 保存
2. 当用户询问之前聊过的内容时，使用 search_memory 检索
3. 日常对话不需要调用记忆工具"""),
    middleware=[CopilotKitMiddleware()],
    state_schema=MessagesState,
)

async def agent_node(state: MessagesState, config: RunnableConfig):
    result = await agent.ainvoke(...)
    
    # Background 自动提取记忆
    try:
        messages = result.get("messages", [])
        if messages:
            await memory_manager.ainvoke({"messages": messages})
    except Exception as e:
        print(f"Background memory extraction error: {e}")
    
    return result
```

### 4. state.py - 移除 mem0 相关字段

```python
from copilotkit import CopilotKitState

class MessagesState(CopilotKitState):
    llm_calls: int = 0
    user_info: dict = {}
    user_id: int | None = 1
    approved: bool = False
    has_inserted_user_info: bool = False
    # 移除 mem0_user_id
```

## 数据库表结构

`store.setup()` 会自动创建以下表：

### store 表

| 字段 | 类型 | 说明 |
|------|------|------|
| prefix | TEXT | 命名空间前缀 |
| key | TEXT | 记忆键 |
| value | JSONB | 记忆内容 |
| created_at | TIMESTAMPTZ | 创建时间 |
| updated_at | TIMESTAMPTZ | 更新时间 |

### store_vectors 表

| 字段 | 类型 | 说明 |
|------|------|------|
| prefix | TEXT | 命名空间前缀 |
| key | TEXT | 记忆键 |
| vector | vector(1536) | 向量 |
| created_at | TIMESTAMPTZ | 创建时间 |

## API 接口

### 管理记忆 (manage_memory)

Agent 可以调用此工具保存/更新/删除记忆：

```json
{
  "action": "create",
  "content": "用户喜欢喝咖啡",
  "key": "preference-coffee"
}
```

### 搜索记忆 (search_memory)

Agent 可以调用此工具搜索历史记忆：

```json
{
  "query": "用户喜欢什么饮品"
}
```

## 常见问题

### Q: 报错 "DEEPSEEK_API_KEY must be set"

A: `create_memory_store_manager` 使用 `init_chat_model` 解析字符串时需要环境变量。改为直接传入 `llm` 实例：

```python
memory_manager = create_memory_store_manager(llm, namespace=("memories",))
```

### Q: 报错 "关系 'store' 不存在"

A: 需要调用 `await store.setup()` 创建表。

### Q: 报错 "extension 'vector' is not available"

A: 需要安装 pgvector 扩展：

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### Q: 报错 "column cannot have more than 2000 dimensions"

A: pgvector HNSW 索引限制 2000 维度。将维度改为 1536：

```python
embeddings = OpenAIEmbeddings(..., dimensions=1536)
store = AsyncPostgresStore.from_conn_string(
    ...,
    index={"dims": 1536, "embed": embeddings},
)
```

### Q: 报错 "expected 2048 dimensions, not 1536"

A: 表已用旧维度创建。需要删除旧表重置迁移：

```sql
DROP TABLE IF EXISTS store_migrations CASCADE;
DROP TABLE IF EXISTS vector_migrations CASCADE;
DROP TABLE IF EXISTS store CASCADE;
DROP TABLE IF EXISTS store_vectors CASCADE;
```

然后重启 FastAPI，`store.setup()` 会重新创建表。

### Q: 报错 "'_AsyncGeneratorContextManager' object has no attribute 'aput'"

A: `AsyncPostgresStore.from_conn_string()` 返回上下文管理器，需要用 `async with`：

```python
async with AsyncPostgresStore.from_conn_string(...) as store:
    await store.setup()
    # 使用 store
```

## 与 mem0 对比

| 维度 | LangMem | mem0 |
|------|---------|------|
| 维护者 | LangChain 官方 | 第三方 |
| 集成度 | 原生 LangGraph 支持 | 需要适配 |
| 存储 | LangGraph Store (Postgres) | 独立 API |
| 工具 | 内置 manage/search 工具 | 自定义 StructuredTool |
| 成本 | 无额外费用 | 需要 API Key |
| 模式 | Hot Path + Background | 仅 Hot Path |

## 参考链接

- [LangMem 官方文档](https://langchain-ai.github.io/langmem/)
- [Hot Path Quickstart](https://langchain-ai.github.io/langmem/hot_path_quickstart/)
- [Background Quickstart](https://langchain-ai.github.io/langmem/background_quickstart/)
- [GitHub 仓库](https://github.com/langchain-ai/langmem)
