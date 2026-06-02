from collections.abc import Sequence
from typing import Any

from langchain_core.tools import BaseTool

from src.graph.state import MessagesState

from .get_weather import get_weather
from .web_search import web_search
from .file.read_file import read_file
from .file.write_file import write_file
from .file.list_files import list_files
from .file.edit_file import edit_file
from .file.bash import bash
from .file.glob import glob
from .todo import write_todo, update_todo_status
from .subagent_tool import run_subagent_tool
from .skill import list_skills, load_skill
from .knowledge_search import search_knowledge

tools = [
    # web_search,
    read_file, write_file, list_files, edit_file, bash, glob, write_todo, update_todo_status, run_subagent_tool,
    list_skills, load_skill, search_knowledge]
