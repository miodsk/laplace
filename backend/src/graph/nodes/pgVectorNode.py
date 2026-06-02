from typing import cast

from langgraph.types import interrupt
from langchain_core.runnables import RunnableConfig

from src.db.postgres import async_session_factory
from src.graph.state import MessagesState
from src.models.user import User


async def get_user_info(user_id: int) -> dict[str, object | None]:
    async with async_session_factory() as session:
        user = await session.get(User, user_id)

    if user is None:
        return {}

    return {
        "id": user.id,
        "name": user.name,
        "age": user.age,
        "address": user.address,
        "school": user.school,
        "balance": float(user.balance),
        "partner_id": user.partner_id,
    }


async def pg_node(state: MessagesState, config: RunnableConfig) -> dict[str, object]:
    # 1. 检查是否已经获得授权
    if not state.get("approved"):
        # interrupt 会暂停执行并等待外部输入
        # 当 graph.resume(value) 被调用时，这里的返回值就是 value
        confirmation = interrupt({
            "type": "approval",
            "content": "是否允许使用您的个人信息来提供更个性化的服务？",
        })

        # 假设 confirmation 传回的是布尔值
        is_approved = bool(confirmation)s
        if not is_approved:
            return {"approved": False, "user_info": {}}

        # 如果授权通过，更新 approved 状态，下一次进入此节点或后续逻辑将持有此状态
        # 注意：这里可以直接继续往下走，或者先 return 状态让 graph 推进
        state["approved"] = True

    # 2. 获取用户信息
    user_id = state.get("user_id") or 1

    # 如果 state 里没信息，去数据库查
    user_info = state.get("user_info")
    if not user_info:
        user_info = await get_user_info(user_id)

    return {"approved": True, "user_info": user_info}
