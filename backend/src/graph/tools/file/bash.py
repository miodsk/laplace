import os
import subprocess
from langchain.tools import tool
from langgraph.types import interrupt
from src.config.config import settings
from src.utils.path import validate_path


# 危险命令列表
DANGEROUS_PATTERNS = [
    # 文件系统破坏
    "rm -rf /",
    "rm -rf ~",
    "rm -rf .",
    "rm -rf *",
    "mkfs",
    "dd if=",
    "> /dev/",
    "chmod -R 777 /",
    "chmod -R 000 /",
    "chown -R",
    
    # 远程代码执行
    "curl | bash",
    "curl | sh",
    "wget | bash",
    "wget | sh",
    "curl.*|.*bash",
    "wget.*|.*sh",
    
    # 权限提升
    "sudo ",
    "su -",
    
    # 危险的 shell 内置
    "eval ",
    "exec ",
    
    # 系统控制
    "shutdown",
    "reboot",
    "halt",
    "poweroff",
    "init 0",
    "init 6",
]


@tool
def bash(command: str) -> str:
    """
    Execute a shell command in the WORK_DIR.
    Args:
        command: The shell command to execute.
    Returns:
        The stdout and stderr of the command.
    """
    import re
    
    # 检查危险命令
    command_lower = command.lower().strip()
    for pattern in DANGEROUS_PATTERNS:
        if pattern.startswith(".*") or ".*" in pattern:
            # 正则匹配
            if re.search(pattern, command_lower):
                return f"Error: Command blocked. Pattern '{pattern}' is not allowed."
        else:
            # 字符串匹配
            if pattern in command_lower:
                return f"Error: Command blocked. '{pattern}' is not allowed."
    
    # 中断，等待用户确认
    result = interrupt({
        "type": "bash_confirm",
        "question": f"确认执行命令？",
        "command": command,
    })
    
    if not result or not result.get("approved"):
        return "Error: User rejected the command"
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=settings.WORK_DIR,
            capture_output=True,
            text=True,
            timeout=30,
        )
        output = ""
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += "\n[STDERR]\n" + result.stderr
        if result.returncode != 0:
            output += f"\n[EXIT CODE] {result.returncode}"
        return output.strip() or "Command executed successfully (no output)"
    except subprocess.TimeoutExpired:
        return "Error: Command timed out (30s limit)"
    except Exception as e:
        return f"Error executing command: {e}"
