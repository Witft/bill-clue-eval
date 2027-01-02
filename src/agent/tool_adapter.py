from mcp.types import Tool
from copy import deepcopy


def to_chat_tool(tool: Tool) -> dict:
    parameters = deepcopy(tool.inputSchema)
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": parameters,
        },
    }
