#!/usr/bin/env python3
"""
增强功能集成测试脚本
测试思想连接者、批判性思考、元认知监控、思想演化追踪
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from second_brain.agent_engine.thought_connector import ThoughtConnector, SemanticSearchEngine
from second_brain.agent_engine.critical_thinker import CriticalThinker, BiasDetector
from second_brain.agent_engine.metacognition_monitor import MetacognitionMonitor
from second_brain.agent_engine.thought_evolution_tracker import ThoughtEvolutionTracker


def test_thought_connector(vault_path: str):
    """测试思想连接者"""
    print("\n" + "="*60)
    print("🔗 测试 1: 思想连接者 (Thought Connector)")
    print("="*60)
    
    connector = ThoughtConnector(vault_path=vault_path)
    search_engine = SemanticSearchEngine(vault_path=vault_path)
    
    # 查找最新的每日笔记
    daily_dir = Path(vault_path) / "daily"
    if not daily_dir.exists():
        print("❌ daily 目录不存在")
        return
    
    daily_notes = sorted(daily_dir.glob("*.md"), reverse=True)
    if not daily_notes:
        print("❌ 没有找到每日笔记")
        return
    
    latest_note = daily_notes[0]
    print(f"📝 分析笔记: {latest_note.name}")
    
    # 查找相关笔记
    related_notes = search_engine.find_related_notes(str(latest_note), top_k=3)
    print(f"🔍 找到 {len(related_notes)} 条相关笔记")
    
    if not related_notes:
        print("⚠️ 没有相关笔记，无法建立连接")
        return
    
    # 生成连接分析
    connections = connector.build_connections(str(latest_note), related_notes)
    print("\n📊 连接分析结果:\n")
    print(connections[:500] + "..." if len(connections) > 500 else connections)
    print("\n✅ 思想连接者测试完成")


def test_critical_thinker(vault_path: str):
    """测试批判性思考伙伴"""
    print("\n" + "="*60)
    print("🧠 测试 2: 批判性思考伙伴 (Critical Thinker)")
    print("="*60)
    
    thinker = CriticalThinker(vault_path=vault_path)
    
    # 查找最新的每日笔记
    daily_dir = Path(vault_path) / "daily"
    daily_notes = sorted(daily_dir.glob("*.md"), reverse=True)
    
    if not daily_notes:
        print("❌ 没有找到每日笔记")
        return
    
    latest_note = daily_notes[0]
    print(f"📝 分析笔记: {latest_note.name}")
    
    # 生成批判性分析
    analysis = thinker.analyze_daily_thinking(str(latest_note))
    print("\n📊 批判性思考分析:\n")
    print(analysis[:500] + "..." if len(analysis) > 500 else analysis)
    
    # 测试认知偏差检测
    with open(latest_note, 'r', encoding='utf-8') as f:
        content = f.read()
    
    biases = BiasDetector.detect_patterns(content)
    print(f"\n⚠️ 检测到的潜在认知偏差: {biases}")
    print("\n✅ 批判性思考伙伴测试完成")


def test_metacognition_monitor(vault_path: str):
    """测试元认知监控器"""
    print("\n" + "="*60)
    print("🤔 测试 3: 元认知监控器 (Metacognition Monitor)")
    print("="*60)
    
    monitor = MetacognitionMonitor(vault_path=vault_path)
    
    # 模拟一次AI交互
    test_question = "如何提高第二大脑的使用效率？"
    test_response = """
要提高第二大脑的使用效率，可以从以下几个方面入手：

1. **定期复盘**: 每天花10分钟回顾今日内容
2. **建立连接**: 主动寻找不同笔记之间的关联
3. **批判性思考**: 对自己的想法进行质疑和反思
4. **持续优化**: 根据使用情况调整工作流程

这些方法可以帮助你更好地利用第二大脑系统。
"""
    
    print(f"❓ 问题: {test_question}")
    print(f"🤖 AI回答: {test_response[:200]}...")
    
    # 监控交互质量
    analysis = monitor.monitor_interaction(
        ai_response=test_response,
        user_question=test_question,
        context="测试场景"
    )
    
    print("\n📊 元认知分析结果:\n")
    print(analysis[:500] + "..." if len(analysis) > 500 else analysis)
    
    # 生成改进报告
    print("\n📈 生成改进报告...")
    report = monitor.generate_improvement_report(days=7)
    print(report[:500] + "..." if len(report) > 500 else report)
    
    print("\n✅ 元认知监控器测试完成")


def test_thought_evolution_tracker(vault_path: str):
    """测试思想演化追踪器"""
    print("\n" + "="*60)
    print("📈 测试 4: 思想演化追踪器 (Thought Evolution Tracker)")
    print("="*60)
    
    tracker = ThoughtEvolutionTracker(vault_path=vault_path)
    
    # 测试主题（可修改为实际主题）
    test_topic = "工作流程优化"
    
    print(f"🎯 追踪主题: {test_topic}")
    
    # 生成演化报告
    evolution_report = tracker.track_evolution(test_topic)
    print("\n📊 思想演化报告:\n")
    print(evolution_report[:500] + "..." if len(evolution_report) > 500 else evolution_report)
    
    # 识别认知模式
    print("\n🧩 识别认知模式...")
    patterns = tracker.identify_cognitive_patterns()
    print(patterns[:500] + "..." if len(patterns) > 500 else patterns)
    
    print("\n✅ 思想演化追踪器测试完成")


def main():
    """主测试函数"""
    # 获取 vault 路径
    vault_path = os.path.expanduser("~/.second_brain/vault")
    
    if not os.path.exists(vault_path):
        print(f"❌ Vault 路径不存在: {vault_path}")
        print("请先运行主程序初始化 vault")
        return
    
    print("🚀 开始测试第二大脑增强功能")
    print(f"📁 Vault 路径: {vault_path}")
    
    # 运行各项测试
    try:
        test_thought_connector(vault_path)
    except Exception as e:
        print(f"❌ 思想连接者测试失败: {e}")
    
    try:
        test_critical_thinker(vault_path)
    except Exception as e:
        print(f"❌ 批判性思考伙伴测试失败: {e}")
    
    try:
        test_metacognition_monitor(vault_path)
    except Exception as e:
        print(f"❌ 元认知监控器测试失败: {e}")
    
    try:
        test_thought_evolution_tracker(vault_path)
    except Exception as e:
        print(f"❌ 思想演化追踪器测试失败: {e}")
    
    print("\n" + "="*60)
    print("🎉 所有测试完成！")
    print("="*60)


if __name__ == "__main__":
    main()
