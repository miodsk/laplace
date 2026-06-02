import os
from langchain.tools import tool
from src.config.config import settings
from src.utils.path import validate_path


@tool
def write_file(path: str, content: str) -> str:
    """
    Write content to a file. Creates parent directories if they don't exist.
    Args:
        path: Relative path to the file from WORK_DIR.
        content: The content to write.
    Returns:
        Success or error message.
    """
    error = validate_path(settings.WORK_DIR, path)
    if error:
        return error
    
    full_path = os.path.normpath(os.path.join(settings.WORK_DIR, path))
    try:
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {e}"
