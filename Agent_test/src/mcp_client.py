# src/mcp_client.py
import aiohttp
import json
import logging
from typing import Dict, List, Any, Optional
from config import Config

logger = logging.getLogger(__name__)


class ObsidianMCPServer:
    """Obsidian MCP 服务器客户端"""

    def __init__(self):
        self.base_url = "http://localhost:27124"
        self.headers = {
            "Authorization": f"Bearer {Config.OBSIDIAN_API_TOKEN}",
            "Content-Type": "application/json"
        }
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def _make_request(self, endpoint: str, method: str = "POST", data: Dict = None) -> Any:
        """发送HTTP请求到MCP服务器"""
        if not self.session:
            raise RuntimeError("Session not initialized. Use async context manager.")

        url = f"{self.base_url}/{endpoint}"
        try:
            async with self.session.request(method, url, json=data, headers=self.headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    logger.error(f"MCP请求失败: {response.status} - {error_text}")
                    raise Exception(f"MCP服务器错误: {error_text}")
        except aiohttp.ClientError as e:
            logger.error(f"连接MCP服务器失败: {e}")
            raise

    async def list_notes(self) -> List[Dict[str, Any]]:
        """获取笔记列表"""
        return await self._make_request("vault/", data={"path": ""})

    async def get_note_content(self, note_path: str) -> str:
        """读取笔记内容"""
        result = await self._make_request("file/", data={"path": note_path})
        return result.get("content", "")

    async def create_note(self, path: str, content: str) -> bool:
        """创建新笔记"""
        result = await self._make_request("file/", method="PUT", data={
            "path": path,
            "content": content
        })
        return result.get("success", False)

    async def update_note(self, path: str, content: str) -> bool:
        """更新笔记"""
        result = await self._make_request("file/", data={
            "path": path,
            "content": content
        })
        return result.get("success", False)

    async def search_notes(self, query: str) -> List[Dict[str, Any]]:
        """搜索笔记"""
        result = await self._make_request("search/", data={"query": query})
        return result.get("results", [])


class MCPClient:
    """MCP客户端管理器"""

    def __init__(self):
        self.obsidian = ObsidianMCPServer()
        self._connected = False

    async def connect(self):
        """连接MCP服务器"""
        try:
            # 测试连接
            async with self.obsidian:
                await self.obsidian.list_notes()
            self._connected = True
            logger.info("✅ MCP客户端连接成功")
        except Exception as e:
            logger.error(f"❌ MCP客户端连接失败: {e}")
            self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected