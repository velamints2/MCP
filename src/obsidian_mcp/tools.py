from mcp import Tool, TextContent
import json
from typing import List, Dict, Any
from .obsidian_client import ObsidianClient


def create_tools(obsidian_client: ObsidianClient) -> List[Tool]:
    """创建 MCP 工具列表"""

    return [
        Tool(
            name="list_notes",
            description="获取 Obsidian 笔记库中的所有笔记列表",
            callback=lambda: json.dumps(obsidian_client.list_notes(), ensure_ascii=False)
        ),

        Tool(
            name="read_note",
            description="读取指定笔记的内容",
            input_schema={
                "type": "object",
                "properties": {
                    "note_path": {
                        "type": "string",
                        "description": "笔记的相对路径，如 'Projects/ProjectA.md'"
                    }
                },
                "required": ["note_path"]
            },
            callback=lambda note_path: obsidian_client.get_note_content(note_path)
        ),

        Tool(
            name="create_note",
            description="创建新笔记",
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "新笔记的路径，如 'Projects/NewProject.md'"
                    },
                    "content": {
                        "type": "string",
                        "description": "笔记内容，支持 Markdown 格式"
                    }
                },
                "required": ["path", "content"]
            },
            callback=lambda path, content: str(obsidian_client.create_note(path, content))
        ),

        Tool(
            name="update_note",
            description="更新现有笔记的内容",
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "笔记路径"
                    },
                    "content": {
                        "type": "string",
                        "description": "新的笔记内容"
                    }
                },
                "required": ["path", "content"]
            },
            callback=lambda path, content: str(obsidian_client.update_note(path, content))
        ),

        Tool(
            name="search_vault",
            description="在笔记库中搜索内容",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索查询，支持 Obsidian 搜索语法"
                    }
                },
                "required": ["query"]
            },
            callback=lambda query: json.dumps(obsidian_client.search_notes(query), ensure_ascii=False)
        ),

        Tool(
            name="get_daily_note",
            description="获取或创建每日笔记",
            input_schema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "日期字符串，格式 YYYY-MM-DD，默认为今天"
                    }
                },
                "required": []
            },
            callback=lambda date=None: obsidian_client.get_daily_note(date)
        ),

        Tool(
            name="create_task",
            description="创建新任务到指定项目",
            input_schema={
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": "任务描述"
                    },
                    "project": {
                        "type": "string",
                        "description": "项目名称，默认为 'Inbox'"
                    }
                },
                "required": ["task"]
            },
            callback=lambda task, project="Inbox": str(obsidian_client.create_task(task, project))
        )
    ]