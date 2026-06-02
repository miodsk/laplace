from copilotkit import CopilotKitState
from typing import Annotated
from pydantic import BaseModel


class TodoItem(BaseModel):
    id: str
    content: str
    status: str = "pending"  # pending | in_progress | completed


class MessagesState(CopilotKitState):
    llm_calls: int = 0
    user_info: dict = {}
    user_id: int | None = 1
    approved: bool = False
    has_inserted_user_info: bool = False
    todos: list[dict] = []
