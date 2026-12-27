import asyncio
import sys
import json

from mcp import ClientSession, StdioServerParameters
from mcp.types import CallToolResult, TextContent
from mcp.client.stdio import stdio_client
from mcp.shared.exceptions import McpError

required_keys = {
    "report_id",
    "start_date",
    "end_date",
    "total_fen",
    "total_yuan",
    "included_count",
    "excluded_count",
    "pending_count",
}


async def main():
    server_params = StdioServerParameters(
        command=sys.executable, args=["-m", "src.mcp_server.server"]
    )
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            init_result = await session.initialize()
            print(f"server名称：{init_result.serverInfo.name}")
            tools_result = await session.list_tools()
            for tool in tools_result.tools:
                print(f"工具名称：{tool.name}")
                print(f"工具描述：{tool.description}")
                print(f"工具输入结构：{json.dumps(tool.inputSchema)}")
                print(f"工具输出结构：{json.dumps(tool.outputSchema)}")

            try:
                # call_result = await session.call_tool("list_reports")
                call_result_summary = await session.call_tool(
                    "get_report_summary",
                    arguments={"report_id": "2026-10-confirmed.html"},
                )
            except McpError as e:
                print(f"McpError: {e.error}")
            else:
                # handle_list_reports_result(call_result)
                print(f"isError: {call_result_summary.isError}")
                print(f"content: {call_result_summary.content}")
                print(f"structuredContent: {call_result_summary.structuredContent}")


def handle_list_reports_result(call_result: CallToolResult) -> None:
    if call_result.isError:
        for content in call_result.content:
            if isinstance(content, TextContent) and content.text.strip():
                print(f"call tool failed, error message is {content.text}")
                return

        print("call tool failed, but there is no error message")
        return

    if (
        call_result.structuredContent is None
        or "result" not in call_result.structuredContent
    ):
        print("there is no result in structured content")
        return

    report_list = call_result.structuredContent["result"]
    if not isinstance(report_list, list):
        print("result is not a list")
        return

    if len(report_list) == 0:
        print("there is no report in list")
        return

    for index, report in enumerate(report_list, start=1):
        print(f"report index {index}: ")
        if not isinstance(report, dict):
            print(f"invalid report type: {type(report).__name__}")
            continue

        missing_keys = required_keys - report.keys()
        if missing_keys:
            print(f"missing keys: {missing_keys}")
            continue

        print(f"report ID: {report['report_id']}")
        print(f"start date: {report['start_date']}")
        print(f"end date: {report['end_date']}")
        print(f"total_yuan: {report['total_yuan']}")


if __name__ == "__main__":
    asyncio.run(main())
