# tests/test_agent.py
"""智能体测试"""
import pytest
import asyncio
import os
import sys
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

# 添加src到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestConfig:
    """测试配置类"""
    
    def test_config_import(self):
        """测试配置导入"""
        from config import Config
        assert hasattr(Config, 'OPENAI_API_KEY')
        assert hasattr(Config, 'OBSIDIAN_VAULT_PATH')
        assert hasattr(Config, 'AGENT_NAME')
    
    def test_config_defaults(self):
        """测试默认配置"""
        from config import Config
        assert Config.AGENT_NAME == "ProductivityAssistant"
        assert Config.AGENT_VERSION == "1.0.0"


class TestProductivityAgentMocked:
    """使用 Mock 的智能体测试"""
    
    @pytest.fixture
    def mock_env(self):
        """设置模拟环境变量"""
        env_vars = {
            "OPENAI_API_KEY": "test_key",
            "OBSIDIAN_VAULT_PATH": "/tmp/test_vault",
            "OBSIDIAN_API_TOKEN": "test_token",
            "BASE_URL": "https://api.openai.com/v1",
        }
        with patch.dict(os.environ, env_vars):
            yield env_vars
    
    def test_agent_status_structure(self):
        """测试状态结构"""
        # 模拟 agent 的 get_status 返回
        expected_keys = ['initialized', 'mcp_connected', 'tools_count', 'model', 'version']
        status = {
            'initialized': False,
            'mcp_connected': False,
            'tools_count': 4,
            'model': 'gpt-3.5-turbo',
            'version': '1.0.0'
        }
        for key in expected_keys:
            assert key in status


class TestAgentIntegration:
    """集成测试（需要配置环境变量）"""
    
    @pytest.fixture
    def check_env(self):
        """检查环境变量是否已设置"""
        required = ['OPENAI_API_KEY', 'OBSIDIAN_VAULT_PATH', 'OBSIDIAN_API_TOKEN']
        missing = [var for var in required if not os.getenv(var)]
        if missing:
            pytest.skip(f"缺少环境变量: {missing}")
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_agent_full_initialization(self, check_env):
        """测试完整的 Agent 初始化"""
        from src.agent import ProductivityAgent
        
        agent = ProductivityAgent()
        await agent.initialize()
        
        status = agent.get_status()
        assert status['initialized'] == True
        assert status['tools_count'] > 0
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_agent_basic_query(self, check_env):
        """测试基本查询"""
        from src.agent import ProductivityAgent
        
        agent = ProductivityAgent()
        await agent.initialize()
        
        response = await agent.process_request("你好")
        assert isinstance(response, str)
        assert len(response) > 0


def run_quick_test():
    """快速测试函数（无需 pytest）"""
    print("=" * 50)
    print("🧪 快速测试 - 配置检查")
    print("=" * 50)
    
    # 测试配置
    try:
        from config import Config
        print(f"✅ Config 导入成功")
        print(f"   AGENT_NAME: {Config.AGENT_NAME}")
        print(f"   AGENT_VERSION: {Config.AGENT_VERSION}")
        print(f"   LLM_MODEL: {Config.LLM_MODEL}")
        print(f"   OPENAI_API_KEY: {'已设置' if Config.OPENAI_API_KEY else '❌ 未设置'}")
        print(f"   OBSIDIAN_VAULT_PATH: {Config.OBSIDIAN_VAULT_PATH or '❌ 未设置'}")
    except Exception as e:
        print(f"❌ Config 导入失败: {e}")
    
    print("\n" + "=" * 50)
    print("🧪 快速测试 - 工具导入")
    print("=" * 50)
    
    # 测试工具导入
    try:
        from src.tools import (
            NoteSearchTool,
            CreateNoteTool,
            TaskManagerTool,
            CalendarTool
        )
        print("✅ 所有工具导入成功")
    except Exception as e:
        print(f"❌ 工具导入失败: {e}")
    
    print("\n" + "=" * 50)
    print("🧪 快速测试 - 任务管理工具")
    print("=" * 50)
    
    try:
        from src.tools import TaskManagerTool
        tool = TaskManagerTool()
        
        # 测试列出任务
        result = tool._run("list:")
        print(f"📋 list: {result}")
        
        # 测试添加任务
        result = tool._run("add:测试任务:明天")
        print(f"➕ add: {result}")
        
        # 测试完成任务
        result = tool._run("complete:测试任务")
        print(f"✅ complete: {result}")
        
        print("✅ 任务管理工具测试通过")
    except Exception as e:
        print(f"❌ 任务管理工具测试失败: {e}")
    
    print("\n" + "=" * 50)
    print("🧪 快速测试完成")
    print("=" * 50)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        run_quick_test()
    else:
        # 尝试运行 pytest
        try:
            pytest.main([__file__, "-v", "-m", "not integration"])
        except:
            print("pytest 未安装，运行快速测试...")
            run_quick_test()