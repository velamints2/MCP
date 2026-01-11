import os
import sys
from mcp.server import Server
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import asyncio
from typing import Any

from .obsidian_client import ObsidianClient
from .tools import create_tools

# 创建服务器实例
server = Server("obsidian-mcp")


@server.list_tools()
async def handle_list_tools() -> list[Any]:
    """返回可用工具列表"""
    vault_path = os.getenv("OBSIDIAN_VAULT_PATH")
    api_token = os.getenv("OBSIDIAN_API_TOKEN")

    if not vault_path or not api_token:
        raise ValueError("请设置 OBSIDIAN_VAULT_PATH 和 OBSIDIAN_API_TOKEN 环境变量")

    obsidian_client = ObsidianClient(vault_path, api_token)
    return create_tools(obsidian_client)


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[Any]:
    """处理工具调用"""
    vault_path = os.getenv("OBSIDIAN_VAULT_PATH")
    api_token = os.getenv("OBSIDIAN_API_TOKEN")

    obsidian_client = ObsidianClient(vault_path, api_token)
    tools = {tool.name: tool for tool in create_tools(obsidian_client)}

    if name not in tools:
        raise ValueError(f"未知工具: {name}")

    tool = tools[name]
    result = tool.callback(**arguments)
    return [{"type": "text", "text": str(result)}]


async def main():
    # 使用 stdio 传输运行服务器
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="obsidian-mcp",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities=None
                )
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())