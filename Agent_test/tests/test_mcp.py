# tests/test_mcp.py
"""MCP 客户端测试"""
import pytest
import asyncio
import os
import sys
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

# 添加路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.mcp_client import MCPClient, ObsidianMCPServer


class TestObsidianMCPServer:
    """测试 ObsidianMCPServer 类"""
    
    @pytest.fixture
    def server(self):
        """创建服务器实例"""
        with patch.dict(os.environ, {"OBSIDIAN_API_TOKEN": "test_token"}):
            return ObsidianMCPServer()
    
    def test_server_init(self, server):
        """测试服务器初始化"""
        assert server.base_url == "http://localhost:27124"
        assert "Authorization" in server.headers
        assert server.session is None
    
    @pytest.mark.asyncio
    async def test_context_manager(self, server):
        """测试异步上下文管理器"""
        async with server:
            assert server.session is not None
        # 退出后 session 应该关闭
    
    @pytest.mark.asyncio
    async def test_make_request_without_session(self, server):
        """测试未初始化 session 时的请求"""
        with pytest.raises(RuntimeError, match="Session not initialized"):
            await server._make_request("test")


class TestMCPClient:
    """测试 MCPClient 类"""
    
    def test_client_init(self):
        """测试客户端初始化"""
        with patch.dict(os.environ, {"OBSIDIAN_API_TOKEN": "test_token"}):
            client = MCPClient()
            assert client._connected == False
            assert client.obsidian is not None
    
    def test_is_connected_property(self):
        """测试 is_connected 属性"""
        with patch.dict(os.environ, {"OBSIDIAN_API_TOKEN": "test_token"}):
            client = MCPClient()
            assert client.is_connected == False
            client._connected = True
            assert client.is_connected == True


class TestMCPIntegration:
    """集成测试（需要运行中的 Obsidian REST API）"""
    
    @pytest.fixture
    def integration_client(self):
        """创建集成测试客户端"""
        if not os.getenv("OBSIDIAN_API_TOKEN"):
            pytest.skip("OBSIDIAN_API_TOKEN 未设置，跳过集成测试")
        return MCPClient()
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_connection(self, integration_client):
        """测试实际连接"""
        await integration_client.connect()
        # 连接可能成功或失败，取决于 Obsidian 是否运行
        # 这里只验证不会抛出未处理的异常


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
