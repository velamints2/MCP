# second_brain/agent_engine/experience_logger.py
import sqlite3
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class ExperienceLogger:
    """
    持久化任务经验记录器。
    将任务的过程（指令、步骤、工具调用、结果）存储到本地 SQLite，
    供后续任务的 RAG 参考或用户审计。
    """
    
    def __init__(self, db_path: str = "data/agent_experience.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS task_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    task_content TEXT,
                    final_result TEXT,
                    execution_json TEXT, -- 存储整个 tool_execution_history
                    success INTEGER
                )
            """)
            conn.commit()

    def log_task(self, task: str, result: str, history: List[Dict], success: bool):
        """记录一次任务的全过程"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO task_history (timestamp, task_content, final_result, execution_json, success)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    datetime.now().isoformat(),
                    task,
                    result,
                    json.dumps(history, ensure_ascii=False),
                    1 if success else 0
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ 记录任务经验失败: {e}")
