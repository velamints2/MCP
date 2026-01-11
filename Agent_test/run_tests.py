#!/usr/bin/env python3
"""
快速功能测试脚本 - 使用 OpenAI 后端避免 HuggingFace 网络问题
"""
import asyncio
import os
import sys
from pathlib import Path

# 添加路径
sys.path.insert(0, str(Path(__file__).parent))

# 设置环境变量
from dotenv import load_dotenv
load_dotenv()


def test_tools_basic():
    """测试基本工具功能"""
    print("=" * 60)
    print("🧪 测试 1: 基本工具功能")
    print("=" * 60)
    
    from src.tools.obsidian_tools import TaskManagerTool
    from src.tools.calendar_tools import CalendarTool
    
    # 任务管理
    task_tool = TaskManagerTool()
    print("\n📋 任务管理工具:")
    print(f"   list: {task_tool._run('list:')}")
    print(f"   add: {task_tool._run('add:完成项目:下周一')}")
    
    # 日历
    calendar_tool = CalendarTool(storage_path="./data/test_calendar.json")
    print("\n📅 日历工具:")
    result = calendar_tool._run(
        title="测试会议",
        start_time="2024-12-01 10:00",
        duration=60
    )
    print(f"   schedule: {result}")
    
    print("\n✅ 基本工具测试通过!")
    return True


def test_vault_indexer():
    """测试 Vault 索引器（使用 OpenAI 后端）"""
    print("\n" + "=" * 60)
    print("🧪 测试 2: Vault 索引器")
    print("=" * 60)
    
    vault_path = os.getenv("OBSIDIAN_VAULT_PATH")
    faiss_dir = os.getenv("FAISS_DIR") or "/Users/macbookair/PycharmProjects/MCP/faiss_index"
    
    print(f"   Vault: {vault_path}")
    print(f"   FAISS: {faiss_dir}")
    
    if not Path(faiss_dir).exists():
        print("❌ FAISS 索引不存在，跳过此测试")
        return False
    
    try:
        # 使用 OpenAI 后端避免 HuggingFace 网络问题
        from src.tools.obsidian_tools import ObsidianVaultIndexer
        
        indexer = ObsidianVaultIndexer(
            vault_path=vault_path,
            faiss_dir=faiss_dir,
            backend='openai',  # 使用 OpenAI 而非本地模型
            model='text-embedding-3-small'
        )
        
        stats = indexer.index_vault()
        print(f"   笔记数: {stats['total_notes']}")
        print(f"   链接数: {stats['total_links']}")
        
        # 测试搜索
        if indexer.searcher and indexer.searcher.count > 0:
            results = indexer.find_related_notes("机器学习", top_k=3)
            print(f"\n   搜索 '机器学习' 结果: {len(results)} 条")
            for r in results[:2]:
                print(f"     - {r.get('title', 'N/A')} (score: {r.get('score', 'N/A')})")
        
        print("\n✅ Vault 索引器测试通过!")
        return True
        
    except Exception as e:
        print(f"❌ Vault 索引器测试失败: {e}")
        return False


def test_note_tools():
    """测试笔记搜索和创建工具"""
    print("\n" + "=" * 60)
    print("🧪 测试 3: 笔记工具")
    print("=" * 60)
    
    vault_path = os.getenv("OBSIDIAN_VAULT_PATH")
    faiss_dir = os.getenv("FAISS_DIR") or "/Users/macbookair/PycharmProjects/MCP/faiss_index"
    
    try:
        from src.tools.obsidian_tools import NoteSearchTool, VaultStatsTool, ObsidianVaultIndexer
        
        # 创建索引器
        indexer = ObsidianVaultIndexer(
            vault_path=vault_path,
            faiss_dir=faiss_dir,
            backend='openai',
            model='text-embedding-3-small'
        )
        indexer.index_vault()
        
        # 测试搜索工具
        search_tool = NoteSearchTool(vault_indexer=indexer)
        print("\n🔍 笔记搜索:")
        result = search_tool._run("Python")
        print(f"   {result[:200]}...")
        
        # 测试统计工具
        stats_tool = VaultStatsTool(vault_indexer=indexer)
        print("\n📊 Vault 统计:")
        result = stats_tool._run()
        print(f"   {result}")
        
        print("\n✅ 笔记工具测试通过!")
        return True
        
    except Exception as e:
        print(f"❌ 笔记工具测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_full_agent():
    """测试完整智能体（需要 OpenAI API）"""
    print("\n" + "=" * 60)
    print("🧪 测试 4: 完整智能体")
    print("=" * 60)
    
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY 未设置，跳过此测试")
        return False
    
    try:
        from src.tools.obsidian_tools import ProductivityAgent as ObsidianAgent
        
        vault_path = os.getenv("OBSIDIAN_VAULT_PATH")
        faiss_dir = os.getenv("FAISS_DIR") or "/Users/macbookair/PycharmProjects/MCP/faiss_index"
        
        print("   正在初始化 Agent...")
        agent = ObsidianAgent(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            vault_path=vault_path,
            faiss_dir=faiss_dir,
            embed_backend='openai',
            embed_model='text-embedding-3-small'
        )
        
        print("   发送测试请求...")
        response = await agent.process_request("帮我列出所有待办任务")
        print(f"\n   响应: {response[:300]}...")
        
        print("\n✅ 完整智能体测试通过!")
        return True
        
    except Exception as e:
        print(f"❌ 完整智能体测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    print("=" * 60)
    print("🚀 MCP 项目功能测试")
    print("=" * 60)
    
    results = []
    
    # 测试 1: 基本工具
    results.append(("基本工具", test_tools_basic()))
    
    # 测试 2: Vault 索引器
    results.append(("Vault 索引器", test_vault_indexer()))
    
    # 测试 3: 笔记工具
    results.append(("笔记工具", test_note_tools()))
    
    # 测试 4: 完整智能体
    results.append(("完整智能体", await test_full_agent()))
    
    # 总结
    print("\n" + "=" * 60)
    print("📋 测试总结")
    print("=" * 60)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        status = "✅" if result else "❌"
        print(f"   {status} {name}")
    
    print(f"\n   总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有测试通过!")
    else:
        print(f"\n⚠️  {total - passed} 个测试失败")


if __name__ == "__main__":
    asyncio.run(main())
