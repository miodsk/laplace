# Thread ID 管理文档

## 概述

Thread ID 用于标识一个对话会话，支持多轮对话的持久化和恢复。

## 架构

```
前端 (React)
    │
    ├─→ userStore (Zustand)
    │       ↓
    │   threadId 状态管理
    │
    ├─→ CopilotSidebar
    │       ↓
    │   threadId prop → 加载历史消息
    │
    └─→ Express 中间层 (4002)
            ↓
        SQLiteAgentRunner
            ↓
        SQLite threads.db
```

## Thread ID 创建流程

### 1. 自动创建（新建对话）

```
用户发送第一条消息
    ↓
CopilotSidebar 发现 threadId = undefined
    ↓
自动生成 UUID 作为 threadId
    ↓
SQLiteAgentRunner.ensureThread() 创建记录
    ↓
Agent 执行 run
    ↓
LLM 自动生成 thread name（2-5个字）
```

### 2. 手动指定（切换对话）

```
用户从下拉框选择 threadId
    ↓
CopilotSidebar 收到 threadId prop
    ↓
SQLiteAgentRunner.connect() 加载历史事件
    ↓
前端回放消息历史
```

## 前端实现

### userStore (Zustand)

```typescript
// src/store/userStore.ts
import { create } from 'zustand'

interface UserState {
  threadId: string | null
  threads: string[]
  setThreadId: (id: string | null) => void
  fetchThreads: () => Promise<void>
  deleteThread: (id: string) => Promise<void>
}

export const useUserStore = create<UserState>()((set, get) => ({
  threadId: null,
  threads: [],
  setThreadId: (id) => set({ threadId: id }),
  fetchThreads: async () => {
    const res = await fetch('http://localhost:4002/threads')
    const data = await res.json()
    set({ threads: data.threads })
  },
  deleteThread: async (id) => {
    await fetch(`http://localhost:4002/threads/${id}`, { method: 'DELETE' })
    const { threadId, threads } = get()
    if (threadId === id) set({ threadId: null })
    set({ threads: threads.filter((t) => t !== id) })
  },
}))
```

### Home.tsx 使用

```typescript
// src/pages/Home.tsx
import { useUserStore } from "../store/userStore"

export default function Home() {
  const { threadId, threads, setThreadId, fetchThreads, deleteThread } = useUserStore()

  useEffect(() => {
    fetchThreads()
  }, [])

  return (
    <>
      {/* 线程选择器 */}
      <Select
        value={threadId || "__new__"}
        onValueChange={(v) => setThreadId(v === "__new__" ? null : v)}
      >
        <SelectItem value="__new__">新建对话</SelectItem>
        {threads.map((id) => (
          <SelectItem key={id} value={id}>{id.slice(0, 8)}...</SelectItem>
        ))}
      </Select>

      {/* CopilotSidebar 传入 threadId */}
      <CopilotSidebar
        threadId={threadId || undefined}
        defaultOpen={true}
      />
    </>
  )
}
```

## 后端实现

### Express 中间层

```typescript
// express/src/index.ts
import express from "express"
import { CopilotRuntime } from "@copilotkit/runtime/v2"
import { createCopilotExpressHandler } from "@copilotkit/runtime/v2/express"
import { LangGraphHttpAgent } from "@copilotkit/runtime/langgraph"
import { SQLiteAgentRunner } from "./sqlite-runner"

const runner = new SQLiteAgentRunner("./data/threads.db")

const runtime = new CopilotRuntime({
  agents: {
    sakiko: new LangGraphHttpAgent({
      url: "http://localhost:8000/ai",
    }),
  },
  runner,
})

const app = express()
app.use(express.json())

// CORS 支持
app.use((req, res, next) => {
  res.header("Access-Control-Allow-Origin", "*")
  res.header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
  res.header("Access-Control-Allow-Headers", "Content-Type, Authorization")
  if (req.method === "OPTIONS") return res.sendStatus(200)
  next()
})

// 线程接口
app.get("/threads", (req, res) => {
  const threads = runner.listThreads()
  res.json({ threads: threads.map((t) => t.id) })
})

app.delete("/threads/:threadId", (req, res) => {
  runner.deleteThread(req.params.threadId)
  res.json({ deleted: req.params.threadId })
})

// CopilotKit 处理器
app.use(
  createCopilotExpressHandler({
    runtime,
    basePath: "/api/copilotkit",
    cors: true,
  })
)

app.listen(4002)
```

### SQLiteAgentRunner

```typescript
// express/src/sqlite-runner.ts
import Database from "better-sqlite3"
import { AgentRunner } from "@copilotkit/runtime/v2"
import { ReplaySubject, Observable } from "rxjs"
import { EventType, compactEvents } from "@ag-ui/client"
import { finalizeRunEvents } from "@copilotkit/shared"

export class SQLiteAgentRunner extends AgentRunner {
  private db: Database.Database

  constructor(dbPath: string) {
    super()
    this.db = new Database(dbPath)
    this.db.pragma("journal_mode = WAL")
    this.init()
  }

  private init() {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS threads (
        thread_id TEXT PRIMARY KEY,
        agent_id TEXT NOT NULL,
        name TEXT,
        archived INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now')),
        updated_at TEXT DEFAULT (datetime('now'))
      )
    `)
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS thread_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        thread_id TEXT NOT NULL,
        run_id TEXT NOT NULL,
        agent_id TEXT NOT NULL,
        event_data TEXT NOT NULL,
        created_at TEXT DEFAULT (datetime('now'))
      )
    `)
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS thread_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        thread_id TEXT NOT NULL,
        run_id TEXT NOT NULL,
        messages_data TEXT NOT NULL,
        created_at TEXT DEFAULT (datetime('now'))
      )
    `)
  }

  // 核心方法
  run(request): Observable<Event> { /* 执行 agent，事件写入 SQLite */ }
  connect(request): Observable<Event> { /* 从 SQLite 读取历史事件并回放 */ }
  listThreads(): ThreadRecord[] { /* 查询所有 thread */ }
  getThreadMessages(threadId): Message[] { /* 获取 thread 消息 */ }
  getThreadState(threadId): StateSnapshot { /* 获取 state 快照 */ }
  deleteThread(threadId): void { /* 删除 thread */ }
  clearThreads(): void { /* 清除所有数据 */ }
}
```

## 数据库结构

### threads 表

| 字段 | 类型 | 说明 |
|------|------|------|
| thread_id | TEXT | 主键，UUID |
| agent_id | TEXT | Agent 标识 |
| name | TEXT | 线程名称（LLM 生成） |
| archived | INTEGER | 是否归档 |
| created_at | TEXT | 创建时间 |
| updated_at | TEXT | 更新时间 |

### thread_events 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 自增主键 |
| thread_id | TEXT | 外键 |
| run_id | TEXT | 运行 ID |
| agent_id | TEXT | Agent 标识 |
| event_data | TEXT | JSON 序列化的 AG-UI 事件 |
| created_at | TEXT | 创建时间 |

### thread_messages 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 自增主键 |
| thread_id | TEXT | 外键 |
| run_id | TEXT | 运行 ID |
| messages_data | TEXT | JSON 序列化的消息数组 |
| created_at | TEXT | 创建时间 |

## API 接口

### GET /threads

获取所有 thread ID 列表。

**响应:**
```json
{
  "threads": ["uuid-1", "uuid-2", "uuid-3"]
}
```

### DELETE /threads/:threadId

删除指定 thread。

**响应:**
```json
{
  "deleted": "uuid-1"
}
```

## 常见问题

### Q: 切换 threadId 后不加载历史消息？

A: 检查以下几点：
1. Express 中间层是否重启
2. CORS 是否正确配置
3. SQLiteAgentRunner.connect() 是否正确实现

### Q: threadId 是怎么生成的？

A: 由 CopilotKit 前端自动生成 UUID，不需要手动创建。

### Q: 两个 Checkpointer 的关系？

A: 
- SQLiteAgentRunner：存储 AG-UI 事件（消息历史）
- LangGraph Checkpointer：存储 Graph State（对话状态）
- 两者共享同一个 thread_id，互补工作

### Q: 如何持久化 thread？

A: 使用 SQLiteAgentRunner 替代 InMemoryAgentRunner，数据会保存到 SQLite 文件。
