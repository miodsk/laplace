import uuid
import json
from langchain.tools import tool, InjectedToolArg
from typing import Annotated


@tool
def write_todo(todos: list[dict]) -> str:
    """
    Create or update the task list. Each task should have 'content' field.
    Call this to break down complex tasks into steps.
    Args:
        todos: List of tasks, each with 'content' (description) and optional 'id' and 'status'.
    Returns:
        JSON string of the updated task list. The agent_node will persist this to state.
    """
    result = []
    for todo in todos:
        task = {
            "id": todo.get("id") or str(uuid.uuid4())[:8],
            "content": todo["content"],
            "status": todo.get("status", "pending"),
        }
        result.append(task)
    # 返回 JSON，方便 agent_node 解析并写入 state
    return json.dumps({"action": "write_todo", "todos": result}, ensure_ascii=False)


@tool
def update_todo_status(todo_id: str, status: str) -> str:
    """
    Update the status of a specific task.
    Args:
        todo_id: The ID of the task to update.
        status: New status: 'pending', 'in_progress', or 'completed'.
    Returns:
        JSON string with the update info. The agent_node will persist this to state.
    """
    if status not in ("pending", "in_progress", "completed"):
        return json.dumps({"error": f"Invalid status '{status}'. Use: pending, in_progress, completed"})
    return json.dumps({"action": "update_todo_status", "todo_id": todo_id, "status": status}, ensure_ascii=False)
