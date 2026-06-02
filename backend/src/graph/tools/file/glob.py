import os
import glob as glob_module
from langchain.tools import tool
from src.config.config import settings


@tool
def glob(pattern: str) -> str:
    """
    Find files matching a glob pattern in WORK_DIR.
    Args:
        pattern: Glob pattern (e.g., "**/*.py", "*.txt", "src/**/*.ts").
    Returns:
        A list of matching file paths (relative to WORK_DIR).
    """
    full_pattern = os.path.join(settings.WORK_DIR, pattern)
    try:
        matches = glob_module.glob(full_pattern, recursive=True)
        if not matches:
            return f"No files found matching pattern: {pattern}"
        relative_paths = [os.path.relpath(m, settings.WORK_DIR) for m in matches]
        relative_paths.sort()
        return f"Found {len(relative_paths)} files:\n" + "\n".join(f"  {p}" for p in relative_paths)
    except Exception as e:
        return f"Error searching files: {e}"
