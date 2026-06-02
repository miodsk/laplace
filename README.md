# Laplace

## 思考题

- 你如何设计知识资产的数据结构?

  ```python
  我是按照笔试要求里的建议来设计的
  {id: string; title: string;content: string;tags: string[];createdAt: string;};
  ——————————————————————————————————————————————————————————————————————--
  class KnowledgeAsset(SQLModel, table=True):
      id: str          # UUID，主键
      title: str       # 标题，索引字段
      content: str     # 正文，TEXT 类型
      tags: list[str]  # 标签数组，PostgreSQL ARRAY
      created_at: datetime
      updated_at: datetime
  ```

- 你如何实现检索?

  ```
  我是将检索封装成了agent的tool，es关键词搜索+pgvector相似度搜索，汇总后根据id去重，也可以把检索流程固定在graph里。
  ```

- 如果要接入真实向量数据库,你会怎么改?

  ```
  已接入pgvector数据库
  ```

- 如果要支持多租户,你会怎么改?

  ```
  首先是要区分知识资产是哪个租户的，我会新增一个租户表，在es以及pg里存数据时带上租户id，pgvector在meta原信息里增加租户id，然后在搜索时根据当前登录租户的id进行过滤，不过这样还是有风险。
  我感觉最好的方法是给每个租户单独开个数据库，这样更加安全，不会搜索到其他租户的知识。
  ```

- 如果这个系统上线到真实 ToB 场景,你最担心的问题是什么?、

  ```
  目前我这个系统仅仅是简单实现，没有用到事务，在crud时可能会出现主数据库存入成功但es，pgvector存入失败的情况，这个是最致命的问题。
  还有个问题是，怎么处理原始数据，不同的租户提供的知识资产也不一样，像excel（给大模型让它将表格形容成文本），pdf扫描件（ocr识别）等。
  ```

## 架构

```
react:5173  ──CopilotKit──▶  express:4002/api/copilotkit  ──LangGraphHttpAgent──▶  backend:8000/ai
```

| 目录 | 技术栈 | 入口 | 启动命令 | 端口 |
|------|--------|------|----------|------|
| `react/` | Vite 8 + React 19 + TypeScript 6 + Tailwind v4 + shadcn | `src/main.tsx` | `npm run dev` | 5173 |
| `express/` | Express + CopilotKit runtime + better-sqlite3 | `src/index.ts` | `npm run dev` | 4002 |
| `backend/` | FastAPI + LangGraph + LangMem + DeepSeek + PostgreSQL + Neo4j | `src/main.py` | `fastapi dev src/main.py` | 8000 |

## 快速启动

### 1. 后端

```bash
cd backend
uv sync                           # 安装依赖
cp .env.example .env              # 配置环境变量（如果有的话）
fastapi dev src/main.py
```

**所需服务：**
- PostgreSQL（需启用 `vector` 扩展）
- Elasticsearch 9.x（需安装 IK 分词插件）

**环境变量（`backend/.env`）：**

```env
DEEPSEEK_API_KEY=sk-xxx
ZHIPU_API_KEY=xxx
BOCHA_API_KEY=sk-xxx
POSTGRES_URL=postgresql://user:pass@localhost:5432/laplace
ASYNC_POSTGRES_URL=postgresql+asyncpg://user:pass@localhost:5432/laplace
WORK_DIR=/path/to/your/workspace
ELASTICSEARCH_URL=http://localhost:9200
```

### 2. Express 中间层

```bash
cd express
npm install
npm run dev
```

### 3. 前端

```bash
cd react
npm install
npm run dev
```

访问 `http://localhost:5173`

## 核心功能

### 知识资产问答（RAG）

知识资产入库时三路写入：

```
POST /knowledge
  ├─ PostgreSQL knowledge_assets 表（主数据）
  ├─ PGVector langchain_pg_embedding 表（语义向量，智谱 Embedding3 1536 维）
  └─ Elasticsearch knowledge_assets 索引（BM25 + IK 中文分词）
```

Agent 通过 `search_knowledge` 工具进行混合检索：

```
用户提问 → search_knowledge
  ├─ PGVector 语义搜索（cosine distance）
  ├─ ES BM25 关键词搜索
  └─ 合并去重（按 asset_id）→ 返回 top 3
```

### 记忆系统（LangMem）

- **Hot Path**：Agent 主动调用 `manage_memory` / `search_memory`
- **Background**：对话后自动提取关键信息（`create_memory_store_manager`）
- 命名空间：`("memories",)`
- 嵌入：智谱 Embedding3，1536 维，需 pgvector 扩展

### Agent 工具

| 工具 | 说明 |
|------|------|
| `search_knowledge` | 知识资产混合检索（PGVector + ES） |
| `manage_memory` / `search_memory` | LangMem 记忆管理 |
| `web_search` | 博查搜索 API |
| `read_file` / `write_file` / `edit_file` | 文件操作 |
| `bash` | Shell 命令（需用户确认） |
| `list_skills` / `load_skill` | 技能加载 |
| `run_subagent_tool` | 子 Agent 调用 |
| `write_todo` / `update_todo_status` | 任务规划 |

### 前端页面

| 路由 | 说明 |
|------|------|
| `/` | 主页（Live2D + CopilotKit 聊天） |
| `/thread` | 对话线程管理 |
| `/knowledge` | 知识资产管理（CRUD + 搜索） |
| `/memory` | Agent 长期记忆查看 |
| `/skill` | 技能管理 |
| `/mcp` | MCP 服务器配置 |

## 项目结构

```
laplace/
├── react/                 # 前端
│   ├── src/
│   │   ├── pages/         # 页面组件
│   │   ├── components/    # UI 组件（shadcn + 自定义）
│   │   ├── store/         # Zustand 状态管理
│   │   └── lib/           # 工具函数
│   └── components.json    # shadcn 配置
├── express/               # CopilotKit 运行时中间层
│   └── src/
│       ├── index.ts       # Express 服务
│       └── sqlite-runner.ts # SQLite 线程存储
├── backend/               # AI 后端
│   ├── src/
│   │   ├── graph/         # LangGraph 工作流
│   │   │   ├── workflow.py    # 图定义（START → agent → END）
│   │   │   ├── nodes/        # 节点（agentNode, pgNode）
│   │   │   ├── tools/        # Agent 工具
│   │   │   └── chains/       # LLM 链
│   │   ├── models/        # SQLModel 数据模型
│   │   ├── modules/       # API 路由模块
│   │   ├── db/            # 数据库连接
│   │   ├── config/        # 配置（pydantic-settings）
│   │   └── utils/         # 工具函数
│   ├── skills/            # Agent 技能文件（.md）
│   └── mcp.json           # MCP 服务器配置
└── docs/                  # 文档
```

## 验证

```bash
# React lint
cd react && npm run lint

# React 构建
cd react && npm run build

# Express 构建
cd express && npm run build

# 后端无测试套件，通过启动服务验证
```

## 注意事项

- 三个工作区各自独立，无根级包管理器
- `.env` 文件不要提交（已在 `.gitignore` 中）
- `frontend/` 目录不存在，前端在 `react/` 目录
- 后端使用 Python 3.14，通过 `uv` 管理依赖
- PGVector 连接字符串需使用 `postgresql+psycopg://` 格式（`vector.py` 自动转换）
