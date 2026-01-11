"""
本地逻辑测试脚本

用于在不依赖 LLM 环境变量和库的情况下，验证存储和扫描逻辑。
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# 将项目根目录添加到路径
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))

from second_brain.storage.obsidian import ObsidianStorage
from second_brain.storage.vault_scanner import VaultScanner
from second_brain.config.settings import Settings

def test_storage_and_scanner():
    test_vault = Path("./test_vault")
    test_vault.mkdir(exist_ok=True)
    
    print(f"--- 开始本地逻辑测试 ---")
    print(f"测试 Vault 路径: {test_vault.absolute()}")
    
    # 1. 测试目录初始化逻辑 (手动模拟 Settings.ensure_vault_structure)
    folders = ["inbox", "daily", "weekly", "notes", "memory", "playbooks"]
    for f in folders:
        (test_vault / f).mkdir(exist_ok=True)
    print("✅ 目录结构初始化成功")
    
    # 2. 测试 ObsidianStorage
    storage = ObsidianStorage(str(test_vault))
    
    # 创建笔记
    note_content = "# Test Note\nThis is a test."
    note_path = storage.create_note("Test Note", note_content, folder="notes", overwrite=True)
    print(f"✅ 笔记创建成功: {note_path}")
    
    # 读取笔记
    read_content = storage.read_note(str(note_path.relative_to(test_vault)))
    assert read_content == note_content
    print("✅ 笔记读取内容匹配")
    
    # 创建 inbox 文件模拟输入
    inbox_path = storage.create_note("test_input", "Some raw input data", folder="inbox", overwrite=True)
    print(f"✅ Inbox 文件创建成功: {inbox_path}")
    
    # 3. 测试 VaultScanner
    scanner = VaultScanner(str(test_vault))
    
    # 测试扫描今日 inbox
    today_inbox = scanner.get_today_inbox()
    assert len(today_inbox) >= 1
    assert any(f.title == "test_input" for f in today_inbox)
    print(f"✅ VaultScanner 成功识别今日 inbox 文件: {len(today_inbox)} 个")
    
    # 测试扫描今日笔记
    today_notes = scanner.get_today_notes()
    assert len(today_notes) >= 1
    assert any(f.title == "Test Note" for f in today_notes)
    print(f"✅ VaultScanner 成功识别今日 notes 文件: {len(today_notes)} 个")
    
    # 4. 测试元数据提取 (模拟 Archivist 逻辑，不触发 LLM 初始化)
    from second_brain.workflows.archivist import Archivist
    # 模拟一个不调用 get_llm 的 archivist 对象
    class MockArchivist(Archivist):
        def __init__(self):
            pass # 绕过构造函数
            
    archivist = MockArchivist()
    metadata = archivist._extract_metadata("tags: [tag1, tag2]\n[[Link1]]")
    assert "tag1" in metadata["tags"]
    assert "Link1" in metadata["links"]
    print(f"✅ Archivist 元数据提取逻辑正确: {metadata}")
    
    print("\n🎉 所有本地逻辑测试通过！")

if __name__ == "__main__":
    try:
        test_storage_and_scanner()
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

