from langchain.tools import tool
from src.graph.nodes.subagent import run_subagent


@tool
def run_subagent_tool(task: str) -> str:
    """
    Delegate a complex task to a subagent with a fresh context.
    Use this when:
    - A task is complex and needs focused execution
    - You want to keep the main context clean
    - A task requires multiple steps that would clutter the main conversation
    
    Args:
        task: A clear, detailed description of what the subagent should do.
              Include all necessary context and expected output format.
    
    Returns:
        The result from the subagent.
    """
    import asyncio
    
    try:
        # Run the subagent
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If we're already in an async context, create a task
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, run_subagent(task))
                result = future.result(timeout=120)
        else:
            result = asyncio.run(run_subagent(task))
        
        return result
    except Exception as e:
        return f"子 Agent 调用失败: {str(e)}"
