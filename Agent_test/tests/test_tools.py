# tests/test_tools.py
"""工具类测试"""
import pytest
import asyncio
import os
import sys
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# 添加路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tools.obsidian_tools import (
    NoteSearchTool,
    CreateNoteTool,
    TaskManagerTool,
    VaultStatsTool,
    ObsidianVaultIndexer,
)
from src.tools.calendar_tools import CalendarTool, ScheduleManager


class TestTaskManagerTool:
    """测试任务管理工具"""
    
    @pytest.fixture
    def tool(self):
        return TaskManagerTool()
    
    def test_list_tasks(self, tool):
        """测试列出任务"""
        result = tool._run("list:")
        assert "📋" in result or "列出" in result
    
    def test_add_task(self, tool):
        """测试添加任务"""
        result = tool._run("add:完成测试:明天")
        assert "➕" in result or "添加" in result
    
    def test_complete_task(self, tool):
        """测试完成任务"""
        result = tool._run("complete:测试任务")
        assert "✅" in result or "完成" in result
    
    def test_invalid_action(self, tool):
        """测试无效操作"""
        result = tool._run("invalid:test")
        assert "⚠️" in result or "未知" in result


class TestCalendarTool:
    """测试日历工具"""
    
    @pytest.fixture
    def tool(self, tmp_path):
        """创建带临时存储的日历工具"""
        storage_path = str(tmp_path / "calendar.json")
        return CalendarTool(storage_path=storage_path)
    
    def test_schedule_event(self, tool):
        """测试安排事件"""
        result = tool._run(
            title="测试会议",
            start_time="2024-12-01 10:00",
            duration=60,
            description="这是一个测试事件"
        )
        assert "✅" in result or "已安排" in result
    
    def test_schedule_event_invalid_time(self, tool):
        """测试无效时间格式"""
        result = tool._run(
            title="测试",
            start_time="invalid-time",
            duration=30
        )
        assert "❌" in result or "失败" in result


class TestScheduleManager:
    """测试日程管理器"""
    
    @pytest.fixture
    def manager(self, tmp_path):
        """创建带临时存储的日程管理器"""
        storage_path = str(tmp_path / "calendar.json")
        return ScheduleManager(storage_path=storage_path)
    
    def test_get_upcoming_events_empty(self, manager):
        """测试空日程"""
        events = manager.get_upcoming_events()
        assert events == []
    
    def test_get_upcoming_events_with_data(self, manager, tmp_path):
        """测试获取即将到来的事件"""
        from datetime import datetime, timedelta
        
        # 创建测试数据
        future_time = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
        test_events = [
            {
                "title": "未来事件",
                "start_time": future_time,
                "end_time": future_time,
            }
        ]
        
        storage_path = tmp_path / "calendar.json"
        with open(storage_path, 'w') as f:
            json.dump(test_events, f)
        
        manager = ScheduleManager(storage_path=str(storage_path))
        events = manager.get_upcoming_events(days=7)
        assert len(events) == 1
        assert events[0]["title"] == "未来事件"


class TestNoteSearchTool:
    """测试笔记搜索工具"""
    
    @pytest.fixture
    def mock_indexer(self):
        """创建模拟的索引器"""
        indexer = Mock()
        indexer.is_indexed = True
        indexer.searcher = Mock()
        indexer.searcher.count = 10
        indexer.find_related_notes.return_value = [
            {
                "title": "测试笔记",
                "score": "0.95",
                "match_type": "语义相似",
                "content_preview": "这是测试内容..."
            }
        ]
        return indexer
    
    def test_search_notes(self, mock_indexer):
        """测试笔记搜索"""
        tool = NoteSearchTool(vault_indexer=mock_indexer)
        result = tool._run("测试查询")
        assert "🔍" in result
        assert "测试笔记" in result
    
    def test_search_no_indexer(self):
        """测试无索引器时的搜索"""
        tool = NoteSearchTool(vault_indexer=None)
        result = tool._run("测试")
        assert "❌" in result


class TestCreateNoteTool:
    """测试创建笔记工具"""
    
    def test_create_note_invalid_format(self):
        """测试无效输入格式"""
        tool = CreateNoteTool(vault_indexer=None)
        result = tool._run("只有标题没有其他部分")
        assert "❌" in result or "格式错误" in result


class TestVaultStatsTool:
    """测试 Vault 统计工具"""
    
    @pytest.fixture
    def mock_indexer(self):
        """创建模拟的索引器"""
        indexer = Mock()
        indexer.is_indexed = True
        indexer.notes = [{"title": "note1"}, {"title": "note2"}]
        indexer.link_graph = {"note1": {"note2"}}
        return indexer
    
    def test_vault_stats(self, mock_indexer):
        """测试获取统计信息"""
        tool = VaultStatsTool(vault_indexer=mock_indexer)
        result = tool._run()
        assert "📊" in result
        assert "2" in result  # 2 篇笔记
    
    def test_vault_stats_not_indexed(self):
        """测试未索引时的统计"""
        indexer = Mock()
        indexer.is_indexed = False
        tool = VaultStatsTool(vault_indexer=indexer)
        result = tool._run()
        assert "❌" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
