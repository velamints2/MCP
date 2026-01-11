"""
Second Brain - Local AI-Powered Knowledge Management System

基于 LangChain + MCP + Obsidian 的本地大模型个人知识管理系统
MVP Phase 1: 对话整理 & 每日复盘
"""

__version__ = "0.1.0"
__author__ = "Local Second Brain Team"

from .config.settings import Settings
from .workflows.archivist import Archivist
from .workflows.reflector import Reflector

__all__ = ["Settings", "Archivist", "Reflector"]





