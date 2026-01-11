"""
Obsidian 存储操作模块

提供对 Obsidian Vault 的文件操作，支持：
1. 直接文件系统操作（推荐，更可靠）
2. REST API 操作（需要 Obsidian Local REST API 插件）
"""

import os
import re
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass


@dataclass
class NoteMetadata:
    """笔记元数据"""
    path: Path
    title: str
    created: datetime
    modified: datetime
    folder: str
    size: int


class ObsidianStorage:
    """
    Obsidian 存储操作类
    
    主要使用文件系统操作，更可靠且不依赖插件
    """
    
    def __init__(self, vault_path: str):
        """
        初始化存储
        
        Args:
            vault_path: Obsidian Vault 根目录路径
        """
        self.vault_path = Path(vault_path)
        if not self.vault_path.exists():
            raise ValueError(f"Vault 路径不存在: {vault_path}")
    
    def _ensure_folder(self, folder: str) -> Path:
        """确保文件夹存在"""
        folder_path = self.vault_path / folder
        folder_path.mkdir(parents=True, exist_ok=True)
        return folder_path
    
    def _sanitize_filename(self, filename: str) -> str:
        """
        清理文件名，移除不安全字符
        
        Args:
            filename: 原始文件名
        
        Returns:
            安全的文件名
        """
        # 移除或替换不安全字符
        unsafe_chars = r'[<>:"/\\|?*]'
        safe_name = re.sub(unsafe_chars, '_', filename)
        # 移除首尾空格和点
        safe_name = safe_name.strip(' .')
        # 限制长度
        if len(safe_name) > 200:
            safe_name = safe_name[:200]
        return safe_name or "untitled"
    
    def create_note(
        self,
        title: str,
        content: str,
        folder: str = "notes",
        overwrite: bool = False
    ) -> Path:
        """
        创建新笔记
        
        Args:
            title: 笔记标题（将作为文件名）
            content: 笔记内容
            folder: 目标文件夹（相对于 Vault 根目录）
            overwrite: 是否覆盖已存在的文件
        
        Returns:
            创建的笔记路径
        
        Raises:
            FileExistsError: 文件已存在且 overwrite=False
        """
        folder_path = self._ensure_folder(folder)
        safe_title = self._sanitize_filename(title)
        note_path = folder_path / f"{safe_title}.md"
        
        if note_path.exists() and not overwrite:
            raise FileExistsError(f"笔记已存在: {note_path}")
        
        note_path.write_text(content, encoding="utf-8")
        return note_path
    
    def read_note(self, path: str) -> str:
        """
        读取笔记内容
        
        Args:
            path: 笔记路径（相对于 Vault 或绝对路径）
        
        Returns:
            笔记内容
        """
        note_path = self._resolve_path(path)
        if not note_path.exists():
            raise FileNotFoundError(f"笔记不存在: {path}")
        return note_path.read_text(encoding="utf-8")
    
    def update_note(self, path: str, content: str) -> Path:
        """
        更新笔记内容
        
        Args:
            path: 笔记路径
            content: 新内容
        
        Returns:
            更新后的笔记路径
        """
        note_path = self._resolve_path(path)
        note_path.write_text(content, encoding="utf-8")
        return note_path
    
    def write_note(self, path: str, content: str) -> Path:
        """
        写入笔记内容（update_note 的别名）
        """
        return self.update_note(path, content)
    
    def append_to_note(self, path: str, content: str) -> Path:
        """
        向笔记追加内容
        
        Args:
            path: 笔记路径
            content: 要追加的内容
        
        Returns:
            笔记路径
        """
        note_path = self._resolve_path(path)
        existing = ""
        if note_path.exists():
            existing = note_path.read_text(encoding="utf-8")
        
        new_content = existing + "\n" + content if existing else content
        note_path.write_text(new_content, encoding="utf-8")
        return note_path
    
    def delete_note(self, path: str) -> bool:
        """
        删除笔记
        
        Args:
            path: 笔记路径
        
        Returns:
            是否成功删除
        """
        note_path = self._resolve_path(path)
        if note_path.exists():
            note_path.unlink()
            return True
        return False
    
    def list_notes(self, folder: Optional[str] = None) -> List[NoteMetadata]:
        """
        列出笔记
        
        Args:
            folder: 指定文件夹（None 表示整个 Vault）
        
        Returns:
            笔记元数据列表
        """
        search_path = self.vault_path / folder if folder else self.vault_path
        notes = []
        
        for md_file in search_path.rglob("*.md"):
            stat = md_file.stat()
            notes.append(NoteMetadata(
                path=md_file,
                title=md_file.stem,
                created=datetime.fromtimestamp(stat.st_ctime),
                modified=datetime.fromtimestamp(stat.st_mtime),
                folder=str(md_file.parent.relative_to(self.vault_path)),
                size=stat.st_size
            ))
        
        return sorted(notes, key=lambda x: x.modified, reverse=True)
    
    def search_notes(self, query: str, folder: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        简单文本搜索笔记
        
        Args:
            query: 搜索关键词
            folder: 限定文件夹
        
        Returns:
            匹配的笔记列表
        """
        results = []
        notes = self.list_notes(folder)
        query_lower = query.lower()
        
        for note in notes:
            try:
                content = note.path.read_text(encoding="utf-8")
                if query_lower in content.lower() or query_lower in note.title.lower():
                    # 提取匹配片段
                    snippet = self._extract_snippet(content, query)
                    results.append({
                        "path": str(note.path),
                        "title": note.title,
                        "snippet": snippet,
                        "modified": note.modified.isoformat()
                    })
            except Exception:
                continue
        
        return results
    
    def _resolve_path(self, path: str) -> Path:
        """解析路径（支持相对路径和绝对路径）"""
        p = Path(path)
        if p.is_absolute():
            resolved = p
        else:
            resolved = self.vault_path / path
            
        # 确保父目录存在
        resolved.parent.mkdir(parents=True, exist_ok=True)
        return resolved
    
    def _extract_snippet(self, content: str, query: str, context_chars: int = 100) -> str:
        """提取包含查询词的片段"""
        query_lower = query.lower()
        content_lower = content.lower()
        
        idx = content_lower.find(query_lower)
        if idx == -1:
            return content[:200] + "..." if len(content) > 200 else content
        
        start = max(0, idx - context_chars)
        end = min(len(content), idx + len(query) + context_chars)
        
        snippet = content[start:end]
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."
        
        return snippet
    
    def get_note_by_title(self, title: str, folder: Optional[str] = None) -> Optional[Path]:
        """
        根据标题查找笔记
        
        Args:
            title: 笔记标题
            folder: 限定文件夹
        
        Returns:
            笔记路径或 None
        """
        search_path = self.vault_path / folder if folder else self.vault_path
        
        # 精确匹配
        exact_path = search_path / f"{title}.md"
        if exact_path.exists():
            return exact_path
        
        # 模糊匹配
        title_lower = title.lower()
        for md_file in search_path.rglob("*.md"):
            if md_file.stem.lower() == title_lower:
                return md_file
        
        return None
    
    def ensure_daily_note(self, date: Optional[datetime] = None) -> Path:
        """
        确保每日笔记存在
        
        Args:
            date: 日期（默认今天）
        
        Returns:
            每日笔记路径
        """
        if date is None:
            date = datetime.now()
        
        date_str = date.strftime("%Y-%m-%d")
        daily_folder = self._ensure_folder("daily")
        daily_path = daily_folder / f"{date_str}.md"
        
        if not daily_path.exists():
            # 创建空的每日笔记模板
            template = f"""---
title: 每日复盘 - {date_str}
created: {datetime.now().isoformat()}
tags: [daily-review]
type: daily
---

# 📅 {date_str}

*等待生成...*
"""
            daily_path.write_text(template, encoding="utf-8")
        
        return daily_path





