import json
from pathlib import Path
from src.agent.tool_adapter import to_chat_tool
from mcp.types import Tool

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TOOLS_FILE = PROJECT_ROOT / "data" / "mcp-tools-6862ee8.json"


def test_to_chat_tool():
    tools = json.loads(TOOLS_FILE.read_text(encoding="UTF-8"))
    list_reports = Tool.model_validate(tools[0])
    get_report_summary = Tool.model_validate(tools[1])
    drilldown_category = Tool.model_validate(tools[2])
    assert to_chat_tool(list_reports) == {
        "type": "function",
        "function": {
            "name": list_reports.name,
            "description": list_reports.description,
            "parameters": {
                "type": "object",
                "properties": {},
                "title": "list_reportsArguments",
            },
        },
    }

    assert to_chat_tool(get_report_summary) == {
        "type": "function",
        "function": {
            "name": get_report_summary.name,
            "description": get_report_summary.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "report_id": {"type": "string", "title":"Report Id"}
                },
                "required": ["report_id"],
                "title": "get_report_summaryArguments",
            },
        },
    }

    assert to_chat_tool(drilldown_category) == {
        "type": "function",
        "function": {
            "name": drilldown_category.name,
            "description": drilldown_category.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "report_id": {"type": "string", "title": "Report Id"},
                    "category": {"type": "string", "title": "Category"},
                    "top_n": {"type": "integer", "title": "Top N", "minimum": 1, "maximum": 20, "default": 5},
                },
                "required": ["report_id", "category"],
                "title": "drilldown_categoryArguments",
            },
        },
    }
