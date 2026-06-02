from typing import Any, cast
import json

from langchain.agents import create_agent
from langchain.agents.middleware.types import AgentState
from langchain_core.messages import SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig

from copilotkit import CopilotKitMiddleware
from copilotkit.langgraph import CopilotKitProperties

from langmem import create_manage_memory_tool, create_search_memory_tool, create_memory_store_manager

from src.graph.chains.agent import llm
from src.graph.state import MessagesState
from src.graph.tools import tools
from src.utils.compress import compress_messages, should_compress
from src.utils.prompt import build_prompt
from src.utils.mcp import get_mcp_tools

# Hot Path 工具（Agent 主动调用）
memory_manage_tool = create_manage_memory_tool(namespace=("memories",))
memory_search_tool = create_search_memory_tool(namespace=("memories",))

# Background 记忆管理器（自动提取）
memory_manager = create_memory_store_manager(
    llm,
    namespace=("memories",),
)

# 合并所有工具
all_tools = [*tools, memory_manage_tool, memory_search_tool]

# 加载 MCP 工具（从 mcp.json 配置）
import os
MCP_CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "mcp.json")


async def init_agent():
    """Initialize agent with MCP tools."""
    global agent, all_tools
    
    try:
        mcp_tools = await get_mcp_tools(MCP_CONFIG)
        if mcp_tools:
            all_tools = [*tools, *mcp_tools, memory_manage_tool, memory_search_tool]
            print(f"✅ Loaded {len(mcp_tools)} MCP tools")
    except Exception as e:
        print(f"⚠️ Failed to load MCP tools: {e}")
    
    # 根据工具动态构建 prompt
    tool_names = [t.name for t in all_tools]
    DYNAMIC_PROMPT = build_prompt(tool_names)
    
    agent = create_agent(
        model=llm,
        tools=all_tools,
        system_prompt=SystemMessage(content=DYNAMIC_PROMPT),
        middleware=[CopilotKitMiddleware()],
        state_schema=MessagesState,
    )


# 初始化 agent（同步版本，启动时调用）
agent = None


async def get_agent():
    """Get or initialize agent."""
    global agent
    if agent is None:
        await init_agent()
    return agent


async def agent_node(state: MessagesState, config: RunnableConfig):
    print("***************************")
    print(f"{str(state)}")
    print("***************************")

    current_agent = await get_agent()
    messages = list(state.get("messages", []))

    if should_compress(messages, max_tokens=900_000):
        print("⚠️ Context compression triggered")
        messages = compress_messages(messages, keep_recent=10, max_tokens=900_000, llm=llm)

    result = await current_agent.ainvoke(
        cast(MessagesState, cast(object, {
            "messages": messages,
            "copilotkit": state.get("copilotkit", {}),
        })),
        config={**config, "recursion_limit": 50},
    )

    todos = list(state.get("todos", []))
    messages = result.get("messages", [])
    for msg in messages:
        if isinstance(msg, ToolMessage) and msg.content:
            try:
                data = json.loads(msg.content) if isinstance(msg.content, str) else None
                if not data or not isinstance(data, dict):
                    continue
                if data.get("action") == "write_todo":
                    todos = data["todos"]
                elif data.get("action") == "update_todo_status":
                    for todo in todos:
                        if todo["id"] == data["todo_id"]:
                            todo["status"] = data["status"]
                            break
            except (json.JSONDecodeError, TypeError):
                continue

    try:
        if messages:
            await memory_manager.ainvoke({"messages": messages})
    except Exception as e:
        print(f"Background memory extraction error: {e}")

    return {
        "messages": messages,
        "todos": todos,
    }
