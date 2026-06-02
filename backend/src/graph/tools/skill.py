import os
import re
from langchain.tools import tool

SKILLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skills")


@tool
def list_skills() -> str:
    """
    List all available skills with their descriptions.
    Use this first to see what skills are available before loading one.
    """
    if not os.path.exists(SKILLS_DIR):
        return "No skills directory found."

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
            skills.append(f"- {name}: {desc}")

    return "Available skills:\n" + "\n".join(skills) if skills else "No skills found."


@tool
def load_skill(name: str) -> str:
    """
    Load a specific skill's full content.
    Args:
        name: Skill file name without extension (e.g., 'git', 'live2d', 'project').
    """
    path = os.path.join(SKILLS_DIR, f"{name}.md")
    if not os.path.exists(path):
        return f"Skill not found: {name}. Use list_skills to see available skills."

    with open(path, "r", encoding="utf-8") as f:
        return f.read()
