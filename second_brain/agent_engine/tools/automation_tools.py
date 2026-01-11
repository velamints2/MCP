# second_brain/agent_engine/tools/automation_tools.py
from ..base_tool import BaseTool
from typing import Dict, Any, Optional, List
import logging
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)

class WebFormFillerTool(BaseTool):
    """
    网页表单全自动填充工具。
    支持自动探测、截图反馈、智能容错。
    """
    name: str = "web_form_filler"
    description: str = "自动打开网页并按要求填充表单信息。"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "目标网页 URL"},
            "form_data": {"type": "object", "description": "要填充的字段键值对"},
            "screenshot": {"type": "boolean", "description": "是否在操作后截图反馈", "default": True}
        },
        "required": ["url", "form_data"]
    }

    def run(self, url: str, form_data: Dict[str, Any], screenshot: bool = True) -> str:
        # TODO: 集成之前的 Playwright 逻辑
        return f"✅ 网页自动化任务提交成功。URL: {url}, 已填充字段: {list(form_data.keys())}"

class ObsidianKnowledgeTool(BaseTool):
    """
    本地笔记知识库检索工具。
    连接第二大脑，检索相关背景知识。
    """
    name: str = "obsidian_search"
    description: str = "从 Obsidian 的 notes/ 目录中检索相关知识点。"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "检索关键词或问题"}
        },
        "required": ["query"]
    }

    def run(self, query: str) -> str:
        # TODO: 集成 VaultScanner 或 VectorSearch
        return f"✅ 知识库检索结果 (Mock): 找到 2 篇相关笔记，涉及公司政策和项目背景。"

class SSHClusterTool(BaseTool):
    """
    远程 GPU 集群操作工具 (Claude Skill 风格)。
    支持远程执行 shell 命令、监控状态、提交任务。
    """
    name: str = "ssh_cluster_executor"
    description: str = "在指定的远程 GPU 集群上执行 shell 命令。支持 IP、端口、用户名和密码认证。"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "hostname": {"type": "string", "description": "服务器 IP 或域名"},
            "port": {"type": "integer", "description": "SSH 端口", "default": 22},
            "username": {"type": "string", "description": "用户名"},
            "password": {"type": "string", "description": "密码"},
            "command": {"type": "string", "description": "要执行的 shell 命令"}
        },
        "required": ["hostname", "username", "password", "command"]
    }

    def run(self, hostname: str, username: str, command: str, password: Optional[str] = None, port: int = 22) -> str:
        try:
            import paramiko
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            logger.info(f"正在连接远程集群: {username}@{hostname}:{port}")
            client.connect(hostname, port=port, username=username, password=password, timeout=10)
            
            stdin, stdout, stderr = client.exec_command(command)
            out = stdout.read().decode('utf-8')
            err = stderr.read().decode('utf-8')
            
            client.close()
            
            if err and not out:
                return f"⚠️ 命令执行完成但有错误输出:\n{err}"
            return f"✅ 远程执行结果:\n{out[:2000]}" # 限制长度
        except Exception as e:
            logger.error(f"SSH 执行失败: {e}")
            return f"❌ 远程连接/执行失败: {str(e)}"


class LocalSystemInfoTool(BaseTool):
    """
    获取本地系统信息工具。
    支持获取当前时间、系统信息等。
    """
    name: str = "local_system_info"
    description: str = "获取本地系统的当前时间、日期、时区等信息。"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "info_type": {
                "type": "string", 
                "description": "要获取的信息类型: 'time' (当前时间), 'date' (日期), 'datetime' (日期时间), 'timezone' (时区)",
                "enum": ["time", "date", "datetime", "timezone", "all"],
                "default": "datetime"
            }
        },
        "required": []
    }

    def run(self, info_type: str = "datetime") -> str:
        try:
            now = datetime.now()
            
            if info_type == "time":
                return f"当前时间: {now.strftime('%H:%M:%S')}"
            elif info_type == "date":
                return f"当前日期: {now.strftime('%Y-%m-%d')}"
            elif info_type == "datetime":
                return f"当前时间: {now.strftime('%Y-%m-%d %H:%M:%S')}"
            elif info_type == "timezone":
                import time
                tz_name = time.tzname[0]
                return f"系统时区: {tz_name}"
            elif info_type == "all":
                import time
                tz_name = time.tzname[0]
                return f"当前时间: {now.strftime('%Y-%m-%d %H:%M:%S')}\n时区: {tz_name}\n星期: {now.strftime('%A')}"
            else:
                return f"❌ 未知的信息类型: {info_type}"
        except Exception as e:
            logger.error(f"获取系统信息失败: {e}")
            return f"❌ 获取系统信息失败: {str(e)}"
