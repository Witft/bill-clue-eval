from mcp.types import Tool


def to_chat_tool(tool: Tool) -> dict:
    input_properties = tool.inputSchema.get("properties", {})
    required = tool.inputSchema.get("required", [])
    parameters = {}
    for name, schema in input_properties.items():
        new_schema = schema.copy()
        title = new_schema.pop("title", None)
        if title:
            new_schema.setdefault("description", title)
        parameters[name] = new_schema

    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": {
                "type": "object",
                "properties": parameters,
                "required": required,
            },
        },
    }
