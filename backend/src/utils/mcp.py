import os
import json
from langchain_mcp_adapters.client import MultiServerMCPClient


def load_mcp_config(config_path: str) -> dict:
    """Load MCP server config from JSON file."""
    if not os.path.exists(config_path):
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("servers", {})


async def get_mcp_tools(config_path: str) -> list:
    """Load MCP tools from config file."""
    servers = load_mcp_config(config_path)
    if not servers:
        return []
    
    client = MultiServerMCPClient(servers)
    tools = await client.get_tools()
    return tools
