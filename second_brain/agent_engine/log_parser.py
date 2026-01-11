# second_brain/agent_engine/log_parser.py
"""
Agent 执行日志解析模块

从 Obsidian vault 的日志文件中解析 Agent 执行日志和对话记录
"""

import re
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import json

logger = logging.getLogger(__name__)


class AgentLogParser:
    """解析 Agent 执行日志和对话记录"""
    
    def __init__(self, vault_path: str):
        self.vault_path = Path(vault_path)
    
    def parse_daily_log(self, date_str: str) -> Dict[str, Any]:
        """
        解析指定日期的日志文件
        
        Args:
            date_str: 日期字符串，格式为 YYYY-MM-DD
            
        Returns:
            包含 agent_logs, conversation_logs, summary 的字典
        """
        daily_file = self.vault_path / "daily" / f"{date_str}.md"
        
        if not daily_file.exists():
            return {
                "success": False,
                "error": f"日志文件不存在: {daily_file}",
                "agentLogs": [],
                "conversationLogs": [],
                "summary": {}
            }
        
        try:
            content = daily_file.read_text(encoding='utf-8')
            agent_logs = self._extract_agent_logs(content)
            conversation_logs = self._extract_conversation_logs(content)
            summary = self._generate_summary(agent_logs, conversation_logs)
            
            return {
                "success": True,
                "agentLogs": agent_logs,
                "conversationLogs": conversation_logs,
                "summary": summary
            }
        except Exception as e:
            logger.error(f"解析日志文件失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "agentLogs": [],
                "conversationLogs": [],
                "summary": {}
            }
    
    def _extract_agent_logs(self, content: str) -> List[Dict[str, Any]]:
        """从内容中提取 Agent 执行日志"""
        logs = []
        
        # 匹配 ## 🧩 AGENT 部分
        agent_pattern = r'## 🧩 AGENT \| ([\d:]+).*?\n(.*?)(?=\n##|$)'
        matches = re.finditer(agent_pattern, content, re.DOTALL)
        
        for match in matches:
            timestamp = match.group(1)
            agent_content = match.group(2)
            
            # 提取任务信息
            task_match = re.search(r'\*\*Original Task\*\*:\s*(.+?)(?:\n|$)', agent_content)
            task = task_match.group(1).strip() if task_match else "Unknown Task"
            
            # 提取执行步骤
            plan_match = re.search(r'\*\*Execution Plan\*\*:\s*```.*?\[(.*?)\]```', agent_content, re.DOTALL)
            plan = plan_match.group(1) if plan_match else ""
            
            # 提取最终结果
            result_match = re.search(r'\*\*Final Result\*\*:\s*(.+?)(?:\n##|\n<details>|$)', agent_content, re.DOTALL)
            result = result_match.group(1).strip() if result_match else ""
            
            logs.append({
                "timestamp": timestamp,
                "type": "ARCHIVE",
                "title": f"Task: {task[:50]}...",
                "content": agent_content.strip()[:1000],  # 限制长度用于显示
                "fullContent": agent_content.strip(),
                "status": "success" if "Final Result" in agent_content else "processing"
            })
        
        return logs
    
    def _extract_conversation_logs(self, content: str) -> List[Dict[str, Any]]:
        """从内容中提取 AI 对话记录"""
        conversations = []
        
        # 匹配 ## 🧩 BROWSER 部分
        browser_pattern = r'## 🧩 (\w+) \| ([\d:]+).*?\n### (.*?)\n(.*?)(?=\n##|$)'
        matches = re.finditer(browser_pattern, content, re.DOTALL)
        
        for match in matches:
            source = match.group(1)
            timestamp = match.group(2)
            topic = match.group(3)
            conv_content = match.group(4)
            
            # 提取 URL（如果有）
            url_match = re.search(r'URL:\s*(https?://[^\s\n]+)', conv_content)
            url = url_match.group(1) if url_match else None
            
            # 提取标题（如果有）
            title_match = re.search(r'\*\*(.+?)\*\*', conv_content)
            title = title_match.group(1) if title_match else topic
            
            # 检测平台
            platform = "Unknown"
            if "deepseek" in (url or "").lower():
                platform = "DeepSeek"
            elif "chatgpt" in (url or "").lower() or "openai" in (url or "").lower():
                platform = "ChatGPT"
            elif "claude" in (url or "").lower():
                platform = "Claude"
            
            # 清理内容
            clean_content = re.sub(r'<details>.*?</details>', '', conv_content, flags=re.DOTALL)
            clean_content = re.sub(r'```.*?```', '', clean_content, flags=re.DOTALL)
            
            conversations.append({
                "timestamp": timestamp,
                "source": source,
                "platform": platform,
                "topic": topic,
                "title": title,
                "url": url,
                "content": clean_content.strip()
            })
        
        return conversations
    
    def _generate_summary(self, agent_logs: List[Dict], conversation_logs: List[Dict]) -> Dict[str, Any]:
        """生成当日小结统计"""
        # 统计数据
        agent_tasks = len(agent_logs)
        conversations = len(conversation_logs)
        
        # 计算成功率
        successful = sum(1 for log in agent_logs if log.get("status") == "success")
        success_rate = int((successful / agent_tasks * 100) if agent_tasks > 0 else 0)
        
        # 提取关键记录
        key_notes = []
        for log in agent_logs:
            title = log.get("title", "")
            if title:
                key_notes.append(title)
        
        # 添加对话摘要
        platforms = set()
        for conv in conversation_logs:
            if conv.get("platform"):
                platforms.add(conv["platform"])
        
        if platforms:
            key_notes.append(f"AI 对话平台: {', '.join(sorted(platforms))}")
        
        return {
            "agentTasks": agent_tasks,
            "conversations": conversations,
            "toolCalls": agent_tasks * 2,  # 估算工具调用次数（每个任务平均2次）
            "successRate": success_rate,
            "keyNotes": key_notes[:10]  # 限制显示条数
        }
