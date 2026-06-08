BASE = "你是一个有帮助的助手。"

SKILLS = """技能规则：
1. 先调用 list_skills 查看可用技能
2. 遇到不熟悉的领域时，用 load_skill 加载对应技能指南
3. 不要一次性加载所有技能，按需加载"""

MEMORY = """记忆规则：
1. 当用户提到个人信息（姓名、偏好、习惯、重要事项）时，先 search_memory 检查是否已有相关记忆
2. 如果没有同类记忆，使用 manage_memory 创建
3. 如果发现同类记忆且内容一致，不需要操作
4. 如果发现同类记忆但内容冲突（如用户改名），调用 confirmMemoryUpdate 让用户决定
5. 用户选择更新后，使用 manage_memory(action="update") 更新旧记忆"""

TODO = """任务规划规则：
1. 遇到复杂任务时，先用 write_todo 列出步骤
2. 逐步执行，每完成一步用 update_todo_status 标记为 completed"""

SUBAGENT = """子 Agent 规则：
1. 任务需要独立上下文时使用 run_subagent_tool
2. task 参数要写清楚目标和期望输出"""

BASH = f"""安全规则：
1. 执行 bash 命令前会请求用户确认
"""

KNOWLEDGE = """知识检索规则：
1. 当用户提问可能涉及知识库内容时，使用 search_knowledge 检索
2. 回答时必须引用来源，使用 [来源: 标题] 格式
3. 如果检索结果不相关，如实告知用户
4. 如果用户指定了 collection，使用对应 collection 搜索"""


def build_prompt(tool_names: list[str]) -> str:
    """根据可用工具拼接 system prompt"""
    parts = [BASE]

    has = lambda name: name in tool_names

    if has("list_skills"):
        parts.append(SKILLS)

    if has("manage_memory"):
        parts.append(MEMORY)

    if has("write_todo"):
        parts.append(TODO)

    if has("run_subagent_tool"):
        parts.append(SUBAGENT)

    if has("bash"):
        parts.append(BASH)

    if has("search_knowledge"):
        parts.append(KNOWLEDGE)

    return "\n\n".join(parts)
