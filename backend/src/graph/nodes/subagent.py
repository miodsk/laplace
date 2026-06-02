import json
from typing import Optional
from langchain.agents import create_agent
from langchain_core.messages import SystemMessage, HumanMessage


async def run_subagent(
    task: str,
    tools: list = None,
    max_iterations: int = 10,
) -> str:
    """
    Run a subagent with a fresh context to complete a specific task.
    """
    # 延迟导入，避免循环依赖
    from src.graph.chains.agent import llm
    from src.graph.tools import tools as default_tools, bash, run_subagent_tool
    
    # 排除危险工具和子 Agent 工具
    excluded_tools = {bash.name, run_subagent_tool.name}
    available_tools = [
        t for t in default_tools 
        if t.name not in excluded_tools
    ]
    
    # Create subagent with fresh context
    subagent = create_agent(
        model=llm,
        tools=available_tools,
        system_prompt=SystemMessage(
            content="""你是一个专注执行任务的子 Agent。
你的任务是完成给定的任务并返回结果。
不要进行无关的对话，直接执行任务并返回结果。
完成后用中文简洁地总结执行结果。"""
        ),
    )
    
    # Run with fresh messages (no parent context)
    try:
        result = await subagent.ainvoke({
            "messages": [HumanMessage(content=task)],
        })
        
        # Extract the final AI message
        messages = result.get("messages", [])
        for msg in reversed(messages):
            if hasattr(msg, 'content') and msg.content:
                return str(msg.content)
        
        return "子 Agent 执行完成，但没有返回内容。"
    except Exception as e:
        return f"子 Agent 执行失败: {str(e)}"
