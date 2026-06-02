import os
from langchain.tools import tool
from src.config.config import settings
from src.utils.path import validate_path


@tool
def edit_file(path: str, old_text: str, new_text: str) -> str:
    """
    Replace specific text in a file.
    Args:
        path: Relative path to the file from WORK_DIR.
        old_text: The text to find and replace.
        new_text: The replacement text.
    Returns:
        Success or error message.
    """
    error = validate_path(settings.WORK_DIR, path)
    if error:
        return error
    
    full_path = os.path.normpath(os.path.join(settings.WORK_DIR, path))
    if not os.path.exists(full_path):
        return f"Error: File not found: {path}"
    try:
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        if old_text not in content:
            return f"Error: Text not found in {path}"
        new_content = content.replace(old_text, new_text, 1)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(new_content)
        return f"Successfully edited {path}"
    except Exception as e:
        return f"Error editing file: {e}"
