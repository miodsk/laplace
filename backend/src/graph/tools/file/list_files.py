import os
from langchain.tools import tool
from src.config.config import settings
from src.utils.path import validate_path


@tool
def list_files(path: str = ".") -> str:
    """
    List files and directories in a directory.
    Args:
        path: Relative path to the directory from WORK_DIR. Defaults to WORK_DIR root.
    Returns:
        A formatted list of files and directories.
    """
    error = validate_path(settings.WORK_DIR, path)
    if error:
        return error
    
    full_path = os.path.normpath(os.path.join(settings.WORK_DIR, path))
    if not os.path.exists(full_path):
        return f"Error: Directory not found: {path}"
    if not os.path.isdir(full_path):
        return f"Error: Not a directory: {path}"
    try:
        entries = []
        for entry in os.listdir(full_path):
            entry_path = os.path.join(full_path, entry)
            if os.path.isdir(entry_path):
                entries.append(f"  [DIR]  {entry}/")
            else:
                size = os.path.getsize(entry_path)
                entries.append(f"  [FILE] {entry} ({size} bytes)")
        if not entries:
            return f"Directory is empty: {path}"
        return f"Contents of {path}:\n" + "\n".join(entries)
    except Exception as e:
        return f"Error listing files: {e}"
