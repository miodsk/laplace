import os
import json
import re
from fastapi import APIRouter
from src.graph.nodes.agentNode import memory_manager

router = APIRouter(prefix="/agent", tags=["agent"])

SKILLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skills")
MCP_CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "mcp.json")


@router.get("/skills")
async def list_skills():
    """列出所有可用技能"""
    if not os.path.exists(SKILLS_DIR):
        return {"skills": []}

    skills = []
    for f in os.listdir(SKILLS_DIR):
        if f.endswith(".md"):
            path = os.path.join(SKILLS_DIR, f)
            name = f[:-3]
            desc = ""
            with open(path, "r", encoding="utf-8") as fh:
                content = fh.read()
                m = re.search(r"^# (.+)", content, re.MULTILINE)
                if m:
                    desc = m.group(1)
            skills.append({"name": name, "description": desc})

    return {"skills": skills}


@router.get("/skills/{name}")
async def get_skill(name: str):
    """获取指定技能内容"""
    path = os.path.join(SKILLS_DIR, f"{name}.md")
    if not os.path.exists(path):
        return {"error": f"Skill not found: {name}"}
    with open(path, "r", encoding="utf-8") as f:
        return {"name": name, "content": f.read()}


@router.get("/mcp")
async def list_mcp():
    """列出所有 MCP Server 配置"""
    if not os.path.exists(MCP_CONFIG):
        return {"servers": {}}
    with open(MCP_CONFIG, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {"servers": data.get("servers", {})}


@router.get("/memories")
async def list_memories():
    """列出所有记忆"""
    try:
        # 通过 memory_manager 的 store 查询
        store = memory_manager.store
        items = await store.asearch(("memories",), limit=50)
        memories = []
        for item in items:
            memories.append({
                "id": item.key,
                "content": item.value.get("content", "") if isinstance(item.value, dict) else str(item.value),
                "created_at": str(item.created_at) if item.created_at else None,
            })
        return {"memories": memories}
    except Exception as e:
        return {"memories": [], "error": str(e)}


@router.get("/memories/search")
async def search_memories(q: str):
    """搜索记忆"""
    try:
        store = memory_manager.store
        items = await store.asearch(("memories",), query=q, limit=10)
        memories = []
        for item in items:
            memories.append({
                "id": item.key,
                "content": item.value.get("content", "") if isinstance(item.value, dict) else str(item.value),
                "score": item.score if hasattr(item, 'score') else None,
            })
        return {"memories": memories}
    except Exception as e:
        return {"memories": [], "error": str(e)}
