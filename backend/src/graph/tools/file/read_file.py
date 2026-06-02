import os
from langchain.tools import tool
from src.config.config import settings
from src.utils.path import validate_path


@tool
def read_file(path: str) -> str:
    """
    Read the content of a file.
    Args:
        path: Relative path to the file from WORK_DIR.
    Returns:
        The content of the file as a string.
    """
    error = validate_path(settings.WORK_DIR, path)
    if error:
        return error
    
    full_path = os.path.normpath(os.path.join(settings.WORK_DIR, path))
    if not os.path.exists(full_path):
        return f"Error: File not found: {path}"
    if not os.path.isfile(full_path):
        return f"Error: Not a file: {path}"
    try:
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {e}"
