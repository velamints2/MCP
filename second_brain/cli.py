"""
Second Brain CLI 入口

提供命令行接口用于：
1. archive - 整理对话/文本为笔记
2. daily - 生成每日复盘
3. weekly - 生成每周复盘
4. init - 初始化 Vault 目录结构

Usage:
    python -m second_brain.cli archive "今天学习了 RAG..."
    python -m second_brain.cli daily
    python -m second_brain.cli weekly
    python -m second_brain.cli init
"""

import argparse
import asyncio
import sys
import os
import time
import logging
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def cmd_archive(args):
    """处理 archive 命令"""
    from .config.settings import get_settings
    from .workflows.archivist import Archivist
    
    settings = get_settings()
    archivist = Archivist(
        vault_path=settings.vault_path,
        target_folder=args.folder or "notes",
        also_save_to_inbox=not args.no_inbox
    )
    
    # 获取输入文本
    if args.text:
        raw_text = args.text
    elif args.file:
        raw_text = Path(args.file).read_text(encoding="utf-8")
    else:
        print("请输入要整理的文本（Ctrl+D 结束输入）:")
        raw_text = sys.stdin.read()
    
    if not raw_text.strip():
        print("❌ 输入文本为空")
        return 1
    
    print(f"📝 正在整理文本...")
    result = archivist.process(raw_text, suggested_title=args.title)
    
    if result.success:
        print(f"✅ 笔记已创建: {result.file_path}")
        print(f"   标题: {result.title}")
        if result.metadata:
            if result.metadata.get("tags"):
                print(f"   标签: {', '.join(result.metadata['tags'])}")
            if result.metadata.get("links"):
                print(f"   链接: {', '.join(result.metadata['links'][:5])}")
        return 0
    else:
        print(f"❌ 处理失败: {result.error}")
        return 1


def cmd_daily(args):
    """处理 daily 命令"""
    from .config.settings import get_settings
    from .workflows.reflector import Reflector
    
    settings = get_settings()
    reflector = Reflector(vault_path=settings.vault_path)
    
    # 解析日期
    date = None
    if args.date:
        try:
            date = datetime.strptime(args.date, "%Y-%m-%d")
        except ValueError:
            print(f"❌ 日期格式错误，应为 YYYY-MM-DD")
            return 1
    
    # 预览模式
    if args.preview:
        print("📊 预览今日复盘输入数据...\n")
        inputs = reflector.preview_daily_inputs(date)
        print(f"日期: {inputs['date']}")
        print(f"Inbox 文件数: {inputs['inbox_count']}")
        print(f"Notes 文件数: {inputs['notes_count']}")
        print(f"是否有数字足迹 (Cognitive Stream): {'是' if inputs.get('daily_note_content') else '否'}")
        print("\n--- Inbox 内容 ---")
        print(inputs['inbox_content'][:1000])
        print("\n--- Notes 内容 ---")
        print(inputs['notes_content'][:1000])
        if inputs.get('daily_note_content'):
            print("\n--- 数字足迹 (Cognitive Stream) ---")
            print(inputs['daily_note_content'][:1000])
        return 0
    
    # 检查是否已存在
    if reflector.check_if_review_exists(date) and not args.force:
        print(f"⚠️  今日复盘已存在。使用 --force 覆盖")
        return 0
    
    print(f"🔄 正在生成每日复盘...")
    result = reflector.generate_daily_review(date, overwrite=args.force)
    
    if result.success:
        print(f"✅ 复盘已生成: {result.file_path}")
        print(f"   日期: {result.date}")
        print(f"   Inbox 文件: {result.stats.get('inbox_count', 0)}")
        print(f"   Notes 文件: {result.stats.get('notes_count', 0)}")
        return 0
    else:
        print(f"❌ 生成失败: {result.error}")
        return 1


def cmd_weekly(args):
    """处理 weekly 命令"""
    from .config.settings import get_settings
    from .workflows.reflector import Reflector
    
    settings = get_settings()
    reflector = Reflector(vault_path=settings.vault_path)
    
    # 解析结束日期
    end_date = None
    if args.end_date:
        try:
            end_date = datetime.strptime(args.end_date, "%Y-%m-%d")
        except ValueError:
            print(f"❌ 日期格式错误，应为 YYYY-MM-DD")
            return 1
    
    print(f"🔄 正在生成每周复盘...")
    result = reflector.generate_weekly_review(end_date, overwrite=args.force)
    
    if result.success:
        print(f"✅ 周报已生成: {result.file_path}")
        print(f"   周期: {result.date}")
        return 0
    else:
        print(f"❌ 生成失败: {result.error}")
        return 1


def cmd_init(args):
    """处理 init 命令 - 初始化 Vault 目录结构"""
    from .config.settings import get_settings
    
    try:
        settings = get_settings()
    except ValueError as e:
        print(f"❌ 配置错误: {e}")
        print("请确保设置了 OBSIDIAN_VAULT_PATH 环境变量")
        return 1
    
    print(f"📁 初始化 Vault 目录结构: {settings.vault_path}")
    settings.ensure_vault_structure()
    
    # 创建示例 memory 文件
    memory_folder = settings.get_folder_path("memory")
    
    persona_path = memory_folder / "persona.md"
    if not persona_path.exists():
        persona_content = """# 个人偏好 (Persona)

## 工作风格
- 偏好简洁、结构化的笔记
- 喜欢使用 Markdown 格式
- 习惯使用双链 [[]] 关联笔记

## 关注领域
- AI / 机器学习
- 个人知识管理
- 效率工具

## 写作习惯
- 中英文混合
- 喜欢用列表和表格

---
*请根据个人情况修改此文件*
"""
        persona_path.write_text(persona_content, encoding="utf-8")
        print(f"   ✅ 创建示例: memory/persona.md")
    
    principles_path = memory_folder / "principles.md"
    if not principles_path.exists():
        principles_content = """# 原则 (Principles)

## 学习原则
1. 费曼学习法：如果不能简单解释，就是没有真正理解
2. 间隔重复：定期回顾重要知识
3. 原子笔记：每篇笔记只包含一个核心概念

## 工作原则
1. 专注当下，一次只做一件事
2. 定期复盘，持续改进
3. 记录 > 记忆

## 生活原则
1. 保持好奇心
2. 终身学习

---
*请根据个人情况修改此文件*
"""
        principles_path.write_text(principles_content, encoding="utf-8")
        print(f"   ✅ 创建示例: memory/principles.md")
    
    print(f"\n✅ Vault 结构初始化完成！")
    print(f"\n目录结构:")
    print(f"  {settings.vault_path}/")
    print(f"  ├── inbox/      # 原始输入")
    print(f"  ├── daily/      # 每日复盘")
    print(f"  ├── weekly/     # 每周复盘")
    print(f"  ├── notes/      # 结构化笔记")
    print(f"  ├── memory/     # 长期记忆")
    print(f"  └── playbooks/  # 模板与 SOP")
    
    return 0


def cmd_status(args):
    """显示系统状态"""
    import os
    from pathlib import Path
    
    print("📊 Second Brain 系统状态\n")
    print("=" * 50)
    
    # 检查环境变量
    vault_path = os.getenv("OBSIDIAN_VAULT_PATH", "")
    api_key = os.getenv("OPENAI_API_KEY", "")
    base_url = os.getenv("BASE_URL", "")
    model = os.getenv("MODEL", "gpt-4-turbo")
    
    print(f"OBSIDIAN_VAULT_PATH: {'✅ ' + vault_path if vault_path else '❌ 未设置'}")
    print(f"OPENAI_API_KEY: {'✅ 已设置' if api_key else '❌ 未设置'}")
    print(f"BASE_URL: {base_url or '默认 OpenAI'}")
    print(f"MODEL: {model}")
    
    # 检查 Vault 目录
    if vault_path and Path(vault_path).exists():
        print(f"\n📁 Vault 目录检查:")
        folders = ["inbox", "daily", "weekly", "notes", "memory", "playbooks", "tasks"]
        for folder in folders:
            folder_path = Path(vault_path) / folder
            status = "✅" if folder_path.exists() else "❌"
            count = len(list(folder_path.glob("*.md"))) if folder_path.exists() else 0
            print(f"  {status} {folder}/ ({count} 文件)")
    
    print("\n" + "=" * 50)
    return 0


def cmd_task(args):
    """处理 task 命令 - 任务生命周期管理"""
    from .agent_engine.skills_hub import skills_hub
    from .config.settings import get_settings
    
    settings = get_settings()
    task_skill = skills_hub.get_skill("task-lifecycle-manager")
    
    if not task_skill:
        print("❌ 未找到 task-lifecycle-manager 技能")
        return 1
        
    print(f"🔄 正在执行任务操作: {args.action}...")
    result = task_skill.logic_module.run(
        action=args.action,
        content=args.content,
        task_id=args.id,
        status=args.status
    )
    print(result)
    return 0


def cmd_ingest(args):
    """处理 ingest 命令：采集认知流碎片"""
    from .agent_engine.cognitive_stream_collector.collector import DataCollector
    from .agent_engine.cognitive_stream_collector.preprocessor import Preprocessor
    from .agent_engine.cognitive_stream_collector.archivist_adapter import ArchivistAdapter
    from .config.settings import get_settings
    
    settings = get_settings()
    collector = DataCollector()
    preproc = Preprocessor()
    archivist = ArchivistAdapter(str(settings.vault_path))
    
    def run_once():
        all_data = []
        # 1. 采集数据
        if args.type == 'chat' or args.type == 'all':
            if args.path:
                all_data.extend(collector.collect_from_chat(args.path))
            elif args.type == 'chat':
                print("⚠️ 采集 Chat 需要提供路径参数")
                return False
                
        if args.type == 'terminal' or args.type == 'all':
            all_data.extend(collector.collect_from_terminal())
            
        if args.type == 'browser' or args.type == 'all':
            all_data.extend(collector.collect_from_browser())
            
        if args.type == 'downloads' or args.type == 'all':
            all_data.extend(collector.collect_from_downloads())
            
        if args.type == 'clipboard' or args.type == 'all':
            all_data.extend(collector.collect_from_clipboard())
            
        if args.type == 'vault' or args.type == 'all':
            v_path = args.path if args.path else str(settings.vault_path)
            if v_path and os.path.isfile(v_path):
                with open(v_path, 'r', encoding='utf-8') as f:
                    all_data.append({
                        "source": "vault_file",
                        "datetime": datetime.fromtimestamp(os.path.getmtime(v_path)).isoformat(),
                        "content": f.read()
                    })
            else:
                all_data.extend(collector.collect_from_vault(v_path))
            
        if not all_data:
            return False
            
        # 2. 清洗
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 🧹 正在解析 {len(all_data)} 条记录...")
        normalized = preproc.normalize(all_data)
        
        # 3. 入库
        archivist.append_to_daily(normalized)
        return True

    if args.interval:
        print(f"🚀 启动实时监控模式，采集频率: {args.interval} 分钟/次")
        print("按 Ctrl+C 停止监控")
        try:
            while True:
                if run_once():
                    print(f"✅ 采集更新完成。")
                else:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] 💤 无新数据。")
                time.sleep(args.interval * 60)
        except KeyboardInterrupt:
            print("\n👋 已停止监控。")
            return 0
    else:
        print(f"📡 正在从源 {args.type} 采集数据...")
        if run_once():
            print("✅ 认知流采集任务完成。")
            return 0
        else:
            print("❌ 未采集到任何碎片数据。")
            return 1


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description="Second Brain - 本地 AI 知识管理系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 初始化 Vault 目录结构
  python -m second_brain.cli init
  
  # 整理一段文本为笔记
  python -m second_brain.cli archive "今天学习了 RAG 的原理..."
  
  # 从文件整理
  python -m second_brain.cli archive --file notes.txt
  
  # 生成每日复盘
  python -m second_brain.cli daily
  
  # 预览每日复盘输入
  python -m second_brain.cli daily --preview
  
  # 生成每周复盘
  python -m second_brain.cli weekly
  
  # 查看系统状态
  python -m second_brain.cli status
"""
    )
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # init 命令
    init_parser = subparsers.add_parser("init", help="初始化 Vault 目录结构")
    init_parser.set_defaults(func=cmd_init)
    
    # archive 命令
    archive_parser = subparsers.add_parser("archive", help="整理文本为笔记")
    archive_parser.add_argument("text", nargs="?", help="要整理的文本")
    archive_parser.add_argument("--file", "-f", help="从文件读取文本")
    archive_parser.add_argument("--title", "-t", help="指定笔记标题")
    archive_parser.add_argument("--folder", help="目标文件夹（默认 notes）")
    archive_parser.add_argument("--no-inbox", action="store_true", help="不保存原始文本到 inbox")
    archive_parser.set_defaults(func=cmd_archive)
    
    # daily 命令
    daily_parser = subparsers.add_parser("daily", help="生成每日复盘")
    daily_parser.add_argument("--date", "-d", help="指定日期 (YYYY-MM-DD)")
    daily_parser.add_argument("--force", "-f", action="store_true", help="覆盖已存在的复盘")
    daily_parser.add_argument("--preview", "-p", action="store_true", help="预览输入数据")
    daily_parser.set_defaults(func=cmd_daily)
    
    # weekly 命令
    weekly_parser = subparsers.add_parser("weekly", help="生成每周复盘")
    weekly_parser.add_argument("--end-date", "-e", help="周结束日期 (YYYY-MM-DD)")
    weekly_parser.add_argument("--force", "-f", action="store_true", help="覆盖已存在的周报")
    weekly_parser.set_defaults(func=cmd_weekly)
    
    # status 命令
    status_parser = subparsers.add_parser("status", help="查看系统状态")
    status_parser.set_defaults(func=cmd_status)

    # task 命令
    task_parser = subparsers.add_parser("task", help="任务生命周期管理 (plan/update)")
    task_parser.add_argument("action", choices=["plan", "update"], help="操作类型")
    task_parser.add_argument("content", nargs="?", default="", help="任务内容描述或日志信息")
    task_parser.add_argument("--id", help="任务 ID")
    task_parser.add_argument("--status", choices=["todo", "in-progress", "done"], help="更新任务状态")
    task_parser.set_defaults(func=cmd_task)
    
    # ingest 命令
    ingest_parser = subparsers.add_parser("ingest", help="采集认知流碎片 (Chat/Terminal/Vault/Browser/Downloads/Clipboard)")
    ingest_parser.add_argument("path", nargs="?", help="Chat 文件路径 (可选)")
    ingest_parser.add_argument("--type", "-t", choices=['chat', 'terminal', 'vault', 'browser', 'downloads', 'clipboard', 'all'], default='all', help="采集源类型")
    ingest_parser.add_argument("--interval", type=int, help="持续监控模式：每隔多少分钟采集一次")
    ingest_parser.set_defaults(func=cmd_ingest)
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return 0
    
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())





