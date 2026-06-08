import os
import re
from langchain.tools import tool

SKILLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "skills")


@tool
def list_skills() -> str:
    """
    List all available skills with their descriptions.
    Use this first to see what skills are available before loading one.
    """
    if not os.path.exists(SKILLS_DIR):
        return "No skills directory found."

    skills = []
    for name in sorted(os.listdir(SKILLS_DIR)):
        skill_path = os.path.join(SKILLS_DIR, name)
        if not os.path.isdir(skill_path):
            continue
        skill_file = os.path.join(skill_path, "SKILL.md")
        if not os.path.exists(skill_file):
            continue
        desc = ""
        with open(skill_file, "r", encoding="utf-8") as fh:
            content = fh.read()
            m = re.search(r"^#\s+(.+)", content, re.MULTILINE)
            if m:
                desc = m.group(1)
        skills.append(f"- {name}: {desc}")

    return "Available skills:\n" + "\n".join(skills) if skills else "No skills found."


@tool
def load_skill(name: str) -> str:
    """
    Load a specific skill's full content.
    Args:
        name: Skill directory name (e.g., 'codex-image').
    """
    skill_file = os.path.join(SKILLS_DIR, name, "SKILL.md")
    if not os.path.exists(skill_file):
        return f"Skill not found: {name}. Use list_skills to see available skills."

    with open(skill_file, "r", encoding="utf-8") as f:
        return f.read()
