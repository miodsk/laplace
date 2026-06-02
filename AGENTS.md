# Repository Guide

## Workspaces

Three independent workspaces, each with its own dependencies and `.env`:

| Directory | Stack | Entry point | Dev command | Port |
|-----------|-------|-------------|-------------|------|
| `react/` | Vite 8 + React 19 + TypeScript 6 + Tailwind v4 + shadcn (radix-nova) | `src/main.tsx` | `npm run dev` | 5173 |
| `express/` | Express + CopilotKit runtime + better-sqlite3 | `src/index.ts` | `npm run dev` (tsx watch) | 4002 |
| `backend/` | FastAPI + LangGraph + LangMem + DeepSeek + PostgreSQL + Neo4j | `src/main.py` | `uvicorn src.main:app --reload` | 8000 |

Run each workspace from its own directory. There is no root-level package manager or monorepo tool.

## Data flow

```
react:5173  ──CopilotKit──▶  express:4002/api/copilotkit  ──LangGraphHttpAgent──▶  backend:8000/ai
```

Express is the CopilotKit runtime middleman. It stores thread metadata in a local SQLite file (`express/data/threads.db`). The backend holds the LangGraph agent, PostgreSQL checkpoint/store, and Neo4j graph models.

## Backend

- Python 3.14, managed with `uv` (`uv.lock`). Activate venv: `source .venv/bin/activate` (or `.venv\Scripts\activate` on Windows).
- Settings are in `src/config/config.py` via pydantic-settings; values come from `backend/.env`.
- Required env vars: `DEEPSEEK_API_KEY`, `POSTGRES_URL`, `ASYNC_POSTGRES_URL`, `ZHIPU_API_KEY`, `BOCHA_API_KEY`, `NEO4J_URI`, `WORK_DIR`.
- Embeddings use 智谱 Embedding3 (1536 dims) — requires `pgvector` extension in PostgreSQL.
- Agent tools are registered in `src/graph/tools/__init__.py`. MCP tools load from `backend/mcp.json` at startup.
- Memory: LangMem with Hot Path (agent-called `manage_memory`/`search_memory`) + Background auto-extraction via `create_memory_store_manager`. Namespace is `("memories",)`.
- Context compression triggers at 900k tokens (`src/utils/compress.py`).
- Graph definition: `src/graph/workflow.py` (currently `START → agent → END`; `pg` node is commented out).

## Frontend (react/)

- Path alias: `@/` → `src/` (configured in `vite.config.ts` and `tsconfig.app.json`).
- Shadcn component config: `components.json` — aliases map to `src/components/ui`, `src/lib/utils`, `src/hooks`.
- CSS variables for theming are in `src/index.css` using oklch. Dark mode uses `.dark` class variant.
- CopilotKit connects to express runtime at `http://localhost:4002/api/copilotkit` with agent `sakiko` (hardcoded in `src/main.tsx`).
- React Compiler is enabled via `@rolldown/plugin-babel` + `babel-plugin-react-compiler` in `vite.config.ts`.
- Routes: `/` (Home), `/thread`, `/mcp`, `/skill`, `/memory`, `/settings`.

## Express (express/)

- CopilotKit runtime wraps a `LangGraphHttpAgent` pointing to `LANGGRAPH_DEPLOYMENT_URL` or `http://localhost:8000/ai`.
- SQLite thread runner (`src/sqlite-runner.ts`) manages thread CRUD and event persistence.
- API: `GET /threads`, `PUT /threads/:id/title`, `DELETE /threads/:id`, plus CopilotKit handler at `/api/copilotkit`.

## Verification

- **React lint**: `cd react && npm run lint`
- **React typecheck + build**: `cd react && npm run build` (runs `tsc -b` then `vite build`)
- **Express build**: `cd express && npm run build` (runs `tsc`)
- **Backend**: No test suite found. Verify by starting the server.

## Env files

Treat `react/.env`, `express/.env`, and `backend/.env` as local secrets — never commit them.

## Ignore

Generated dirs: `react/node_modules`, `react/dist`, `express/node_modules`, `express/dist`, `express/data/`, `backend/.venv`, `backend/__pycache__`.
