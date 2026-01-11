# src/tools/calendar_tools.py
from langchain.tools import BaseTool
from typing import Type, Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import json
import logging

logger = logging.getLogger(__name__)


class ScheduleEventInput(BaseModel):
    title: str = Field(description="事件标题")
    start_time: str = Field(description="开始时间 (格式: YYYY-MM-DD HH:MM)")
    duration: int = Field(default=60, description="持续时间（分钟）")
    description: Optional[str] = Field(default=None, description="事件描述")


class CalendarTool(BaseTool):
    name: str = "schedule_event"
    description: str = "安排日历事件"
    args_schema: Type[BaseModel] = ScheduleEventInput
    storage_path: str = "./data/calendar.json"

    def __init__(self, storage_path: str = "./data/calendar.json", **kwargs):
        super().__init__(storage_path=storage_path, **kwargs)

    def _run(self, title: str, start_time: str, duration: int = 60, description: str = None) -> str:
        """安排新事件"""
        try:
            # 解析时间
            start_dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
            end_dt = start_dt + timedelta(minutes=duration)

            event = {
                "title": title,
                "start_time": start_time,
                "end_time": end_dt.strftime("%Y-%m-%d %H:%M"),
                "duration": duration,
                "description": description,
                "created_at": datetime.now().isoformat()
            }

            # 保存到本地文件（后续可以集成Google Calendar等）
            events = self._load_events()
            events.append(event)
            self._save_events(events)

            return f"✅ 事件已安排: {title} ({start_time}, 持续{duration}分钟)"

        except Exception as e:
            return f"❌ 安排事件失败: {str(e)}"

    def _load_events(self) -> List[Dict]:
        """加载事件数据"""
        try:
            with open(self.storage_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _save_events(self, events: List[Dict]):
        """保存事件数据"""
        import os
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(events, f, ensure_ascii=False, indent=2)


class ScheduleManager:
    """日程管理器"""

    def __init__(self, storage_path: str = "./data/calendar.json"):
        self.storage_path = storage_path

    def get_upcoming_events(self, days: int = 7) -> List[Dict]:
        """获取即将到来的事件"""
        events = self._load_events()
        now = datetime.now()
        future_events = []

        for event in events:
            try:
                event_time = datetime.strptime(event['start_time'], "%Y-%m-%d %H:%M")
                if now <= event_time <= now + timedelta(days=days):
                    future_events.append(event)
            except (KeyError, ValueError):
                continue

        return sorted(future_events, key=lambda x: x['start_time'])

    def _load_events(self) -> List[Dict]:
        """加载事件数据"""
        try:
            with open(self.storage_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []
def get_tools(**kwargs):
    """供 ToolRegistry 调用的工厂函数"""
    return [CalendarTool()]
