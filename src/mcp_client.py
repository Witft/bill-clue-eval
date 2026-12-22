import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_server.server"]
    )
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            init_result = await session.initialize()
            print(f"server名称：{init_result.serverInfo.name}")
            result = await session.list_tools()
            for tool in result.tools:
                print(f"工具名称：{tool.name}")
                print(f"工具描述：{tool.description}")
                print(f"工具输入结构：{tool.inputSchema}")

if __name__ == "__main__":
    asyncio.run(main())