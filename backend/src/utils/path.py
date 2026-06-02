import os


def validate_path(work_dir: str, path: str) -> str | None:
    """
    Validate that the resolved path is within WORK_DIR.
    Returns None if valid, error message if invalid.
    """
    # Resolve the full path
    full_path = os.path.normpath(os.path.join(work_dir, path))
    work_dir_norm = os.path.normpath(work_dir)
    
    # Check if the resolved path is within WORK_DIR
    if not full_path.startswith(work_dir_norm + os.sep) and full_path != work_dir_norm:
        return f"Error: Access denied. Path '{path}' is outside the allowed directory."
    
    return None
