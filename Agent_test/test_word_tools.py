#!/usr/bin/env python3
# Agent_test/test_word_tools.py
"""
Word 工具功能测试脚本

演示如何使用 Word 文档填充工具
"""

import sys
import os
from pathlib import Path

# Setup paths
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.append(str(PROJECT_ROOT))
sys.path.append(str(PROJECT_ROOT / "Agent_test"))

import asyncio
from src.agent import ProductivityAgent

async def test_word_tools():
    print("🧪 测试 Word 文档工具...")
    print("=" * 60)
    
    # 初始化 Agent
    agent = ProductivityAgent()
    
    # 打印加载的工具
    print("\n📋 已加载的文档与 Word 工具:")
    word_tools = [t for t in agent.tools if 'word' in t.name.lower() or 'doc' in t.name.lower()]
    for tool in word_tools:
        print(f"  ✅ {tool.name}: {tool.description[:50]}...")
    
    if not word_tools:
        print("  ⚠️ 未找到 Word 工具")
        return
    
    print("\n" + "=" * 60)
    print("💡 使用提示:")
    print("  1. 将您的 Word 模板放在: Agent_test/templates/ 目录")
    print("  2. 在模板中使用 {{ 字段名 }} 格式定义占位符")
    print("  3. 通过 Agent 调用 fill_word_document 工具填充数据")
    print("\n示例命令:")
    print("  Agent: 列出所有可用的 Word 模板")
    print("  Agent: 从模板中提取字段")
    print("  Agent: 填充 Word 文档")

if __name__ == "__main__":
    asyncio.run(test_word_tools())
