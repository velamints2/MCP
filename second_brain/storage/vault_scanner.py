"""
Vault 扫描器模块

解决 "如何获取今天产生的所有文件" 问题

策略：
1. 基于文件系统的 mtime（修改时间）判断
2. 扫描特定目录（inbox, notes）
3. 支持日期范围查询
"""

import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass


@dataclass
class FileInfo:
    """文件信息"""
    path: Path
    title: str
    folder: str
    content: str
    created: datetime
    modified: datetime
    is_new_today: bool  # 今天新创建
    is_modified_today: bool  # 今天修改过


class VaultScanner:
    """
    Vault 扫描器
    
    用于扫描和检测 Vault 中的文件变化
    """
    
    def __init__(self, vault_path: str):
        """
        初始化扫描器
        
        Args:
            vault_path: Obsidian Vault 根目录
        """
        self.vault_path = Path(vault_path)
        if not self.vault_path.exists():
            raise ValueError(f"Vault 路径不存在: {vault_path}")
    
    def _get_day_range(self, date: datetime) -> Tuple[datetime, datetime]:
        """获取某天的时间范围（00:00:00 - 23:59:59）"""
        start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1) - timedelta(microseconds=1)
        return start, end
    
    def _is_same_day(self, dt: datetime, target_date: datetime) -> bool:
        """判断两个时间是否是同一天"""
        return dt.date() == target_date.date()
    
    def scan_folder(
        self,
        folder: str,
        date: Optional[datetime] = None,
        include_content: bool = True
    ) -> List[FileInfo]:
        """
        扫描指定文件夹中的文件
        
        Args:
            folder: 文件夹名称（相对于 Vault）
            date: 目标日期（None 表示今天）
            include_content: 是否包含文件内容
        
        Returns:
            文件信息列表
        """
        if date is None:
            date = datetime.now()
        
        folder_path = self.vault_path / folder
        if not folder_path.exists():
            return []
        
        results = []
        day_start, day_end = self._get_day_range(date)
        
        for md_file in folder_path.rglob("*.md"):
            try:
                stat = md_file.stat()
                created = datetime.fromtimestamp(stat.st_ctime)
                modified = datetime.fromtimestamp(stat.st_mtime)
                
                # 检查是否今天创建或修改
                is_new = self._is_same_day(created, date)
                is_modified = self._is_same_day(modified, date)
                
                content = ""
                # 性能优化：只有在真正需要（日期匹配）且 include_content 为 True 时才读取内容
                if include_content and (is_new or is_modified):
                    try:
                        content = md_file.read_text(encoding="utf-8")
                    except Exception:
                        content = "[无法读取内容]"
                
                results.append(FileInfo(
                    path=md_file,
                    title=md_file.stem,
                    folder=str(md_file.parent.relative_to(self.vault_path)),
                    content=content,
                    created=created,
                    modified=modified,
                    is_new_today=is_new,
                    is_modified_today=is_modified
                ))
            except Exception as e:
                print(f"Warning: 扫描文件失败 {md_file}: {e}")
                continue
        
        return results
    
    def get_today_inbox(self, date: Optional[datetime] = None) -> List[FileInfo]:
        """
        获取今天 inbox 中的内容
        
        Args:
            date: 目标日期
        
        Returns:
            今天在 inbox 中创建或修改的文件
        """
        files = self.scan_folder("inbox", date)
        # 只返回今天创建或修改的文件
        return [f for f in files if f.is_new_today or f.is_modified_today]
    
    def get_today_notes(self, date: Optional[datetime] = None) -> List[FileInfo]:
        """
        获取今天创建或修改的笔记
        
        Args:
            date: 目标日期
        
        Returns:
            今天在 notes 中创建或修改的文件
        """
        files = self.scan_folder("notes", date)
        return [f for f in files if f.is_new_today or f.is_modified_today]
    
    def get_today_changed_notes(self) -> List[FileInfo]:
        """获取今天发生变化的所有笔记（inbox 和 notes）"""
        inbox = self.scan_folder("inbox")
        notes = self.scan_folder("notes")
        return [f for f in (inbox + notes) if f.is_modified_today]

    def get_memory_content(self) -> Dict[str, str]:
        """
        读取长期记忆内容
        
        Returns:
            {memory_type: content} 字典
        """
        memory_folder = self.vault_path / "memory"
        memory_files = {
            "persona": "persona.md",
            "principles": "principles.md",
            "glossary": "glossary.md"
        }
        
        result = {}
        for key, filename in memory_files.items():
            file_path = memory_folder / filename
            if file_path.exists():
                try:
                    result[key] = file_path.read_text(encoding="utf-8")
                except Exception:
                    result[key] = ""
            else:
                result[key] = ""
        
        return result
    
    def get_today_tasks(self, date: Optional[datetime] = None) -> List[FileInfo]:
        """获取今天创建或修改的任务记录"""
        files = self.scan_folder("tasks", date)
        return [f for f in files if f.is_new_today or f.is_modified_today]

    def get_daily_summary_inputs(
        self,
        date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        获取每日复盘所需的全部输入
        
        这是 Reflector Pipeline 的主要数据源
        
        Args:
            date: 目标日期
        
        Returns:
            包含 inbox_content, notes_content, memory_content, task_content 的字典
        """
        if date is None:
            date = datetime.now()
        
        # 获取今日 inbox
        inbox_files = self.get_today_inbox(date)
        inbox_content = self._format_files_for_llm(inbox_files, "inbox")
        
        # 获取今日笔记
        notes_files = self.get_today_notes(date)
        notes_content = self._format_files_for_llm(notes_files, "notes")

        # 获取今日任务
        task_files = self.get_today_tasks(date)
        task_content = self._format_files_for_llm(task_files, "tasks")
        
        # 获取长期记忆
        memory = self.get_memory_content()
        memory_content = self._format_memory_for_llm(memory)
        
        # 获取现有的每日笔记内容 (用于包含 Cognitive Stream)
        daily_note_path = self.vault_path / "daily" / f"{date.strftime('%Y-%m-%d')}.md"
        daily_note_content = ""
        if daily_note_path.exists():
            try:
                daily_note_content = daily_note_path.read_text(encoding="utf-8")
            except:
                pass

        return {
            "date": date.strftime("%Y-%m-%d"),
            "inbox_content": inbox_content,
            "inbox_count": len(inbox_files),
            "notes_content": notes_content,
            "notes_count": len(notes_files),
            "task_content": task_content,
            "task_count": len(task_files),
            "memory_content": memory_content,
            "daily_note_content": daily_note_content,
            "raw_files": {
                "inbox": inbox_files,
                "notes": notes_files,
                "tasks": task_files
            }
        }
    
    def _format_files_for_llm(self, files: List[FileInfo], folder_type: str) -> str:
        """将文件列表格式化为 LLM 可读的文本"""
        if not files:
            return f"今日 {folder_type} 无新增内容"
        
        parts = [f"## 今日 {folder_type} 内容 ({len(files)} 个文件)\n"]
        
        for i, f in enumerate(files, 1):
            status = "🆕 新建" if f.is_new_today else "📝 修改"
            parts.append(f"### {i}. {f.title} ({status})")
            parts.append(f"- 路径: `{f.folder}/{f.title}.md`")
            parts.append(f"- 修改时间: {f.modified.strftime('%H:%M')}")
            parts.append(f"\n{f.content[:1000]}...")  # 限制内容长度
            parts.append("\n---\n")
        
        return "\n".join(parts)
    
    def _format_memory_for_llm(self, memory: Dict[str, str]) -> str:
        """将长期记忆格式化为 LLM 可读的文本"""
        parts = ["## 长期记忆\n"]
        
        if memory.get("persona"):
            parts.append("### 个人偏好 (Persona)")
            parts.append(memory["persona"][:500])
            parts.append("\n")
        
        if memory.get("principles"):
            parts.append("### 原则 (Principles)")
            parts.append(memory["principles"][:500])
            parts.append("\n")
        
        if memory.get("glossary"):
            parts.append("### 术语表 (Glossary)")
            parts.append(memory["glossary"][:500])
            parts.append("\n")
        
        if len(parts) == 1:
            return "暂无长期记忆配置（建议在 memory/ 目录下创建 persona.md, principles.md）"
        
        return "\n".join(parts)
    
    def get_files_in_date_range(
        self,
        folder: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[FileInfo]:
        """
        获取日期范围内创建或修改的文件
        
        用于周报等场景
        
        Args:
            folder: 文件夹
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            文件列表
        """
        all_files = self.scan_folder(folder, include_content=True)
        
        return [
            f for f in all_files
            if start_date <= f.modified <= end_date or start_date <= f.created <= end_date
        ]





