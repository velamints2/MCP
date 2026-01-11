"""
Pipeline 1: The Archivist (对话整理)

核心功能：将原始对话/杂乱文本整理成结构化的 Obsidian 笔记

流程：
1. 接收原始文本
2. 调用 LLM 进行结构化整理
3. 提取/生成文件名
4. 写入 Obsidian notes/ 目录
"""

import re
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
from dataclasses import dataclass

from ..config.prompts import get_note_organizer_prompt, get_filename_prompt
from ..core.llm import LLMClient, get_llm
from ..storage.obsidian import ObsidianStorage


@dataclass
class ArchivistResult:
    """Archivist 处理结果"""
    success: bool
    title: str
    file_path: Optional[Path]
    content: str
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class Archivist:
    """
    The Archivist - 对话整理 Pipeline
    
    将杂乱的对话/文本整理成结构化的 Obsidian 笔记
    
    Usage:
        archivist = Archivist(vault_path="/path/to/vault")
        result = archivist.process("今天学习了 RAG 的原理...")
        # or
        result = await archivist.aprocess("今天学习了 RAG 的原理...")
    """
    
    def __init__(
        self,
        vault_path: str,
        llm_client: Optional[LLMClient] = None,
        target_folder: str = "notes",
        also_save_to_inbox: bool = True
    ):
        """
        初始化 Archivist
        
        Args:
            vault_path: Obsidian Vault 路径
            llm_client: LLM 客户端（可选，默认使用全局单例）
            target_folder: 整理后笔记存放的文件夹
            also_save_to_inbox: 是否同时将原始文本保存到 inbox
        """
        self.storage = ObsidianStorage(vault_path)
        self.llm = llm_client or get_llm()
        self.target_folder = target_folder
        self.also_save_to_inbox = also_save_to_inbox
    
    def process(self, raw_text: str, suggested_title: Optional[str] = None) -> ArchivistResult:
        """
        处理原始文本，生成结构化笔记
        
        Args:
            raw_text: 原始文本（对话/笔记/想法）
            suggested_title: 建议的标题（可选）
        
        Returns:
            ArchivistResult 对象
        """
        try:
            # Step 1: 保存原始文本到 inbox（可选）
            if self.also_save_to_inbox:
                self._save_to_inbox(raw_text)
            
            # Step 2: 调用 LLM 整理文本
            organized_content = self._organize_with_llm(raw_text)
            
            # Step 3: 提取或生成标题
            title = suggested_title or self._extract_or_generate_title(organized_content, raw_text)
            
            # Step 4: 写入笔记
            file_path = self.storage.create_note(
                title=title,
                content=organized_content,
                folder=self.target_folder,
                overwrite=False
            )
            
            # 提取元数据
            metadata = self._extract_metadata(organized_content)
            
            return ArchivistResult(
                success=True,
                title=title,
                file_path=file_path,
                content=organized_content,
                metadata=metadata
            )
        
        except FileExistsError as e:
            # 文件已存在，尝试使用时间戳后缀
            title_with_ts = f"{title}_{datetime.now().strftime('%H%M%S')}"
            try:
                file_path = self.storage.create_note(
                    title=title_with_ts,
                    content=organized_content,
                    folder=self.target_folder,
                    overwrite=False
                )
                return ArchivistResult(
                    success=True,
                    title=title_with_ts,
                    file_path=file_path,
                    content=organized_content,
                    metadata=self._extract_metadata(organized_content)
                )
            except Exception as inner_e:
                return ArchivistResult(
                    success=False,
                    title=title,
                    file_path=None,
                    content=organized_content,
                    error=f"创建笔记失败: {str(inner_e)}"
                )
        
        except Exception as e:
            return ArchivistResult(
                success=False,
                title=suggested_title or "untitled",
                file_path=None,
                content="",
                error=f"处理失败: {str(e)}"
            )
    
    async def aprocess(self, raw_text: str, suggested_title: Optional[str] = None) -> ArchivistResult:
        """
        异步处理原始文本
        
        Args:
            raw_text: 原始文本
            suggested_title: 建议的标题
        
        Returns:
            ArchivistResult 对象
        """
        try:
            # Step 1: 保存原始文本到 inbox
            if self.also_save_to_inbox:
                self._save_to_inbox(raw_text)
            
            # Step 2: 异步调用 LLM
            prompt = get_note_organizer_prompt(raw_text)
            organized_content = await self.llm.agenerate(prompt)
            
            # Step 3: 提取或生成标题
            title = suggested_title or self._extract_or_generate_title(organized_content, raw_text)
            
            # Step 4: 写入笔记
            file_path = self.storage.create_note(
                title=title,
                content=organized_content,
                folder=self.target_folder,
                overwrite=False
            )
            
            metadata = self._extract_metadata(organized_content)
            
            return ArchivistResult(
                success=True,
                title=title,
                file_path=file_path,
                content=organized_content,
                metadata=metadata
            )
        
        except Exception as e:
            return ArchivistResult(
                success=False,
                title=suggested_title or "untitled",
                file_path=None,
                content="",
                error=f"处理失败: {str(e)}"
            )
    
    def _organize_with_llm(self, raw_text: str) -> str:
        """使用 LLM 整理文本"""
        prompt = get_note_organizer_prompt(raw_text)
        return self.llm.generate(prompt)
    
    def _save_to_inbox(self, raw_text: str) -> Path:
        """将原始文本保存到 inbox"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        title = f"inbox_{timestamp}"
        
        content = f"""---
captured: {datetime.now().isoformat()}
status: unprocessed
---

# 原始输入

{raw_text}
"""
        return self.storage.create_note(
            title=title,
            content=content,
            folder="inbox",
            overwrite=True
        )
    
    def _extract_or_generate_title(self, organized_content: str, raw_text: str) -> str:
        """
        从整理后的内容中提取标题，或使用 LLM 生成
        """
        # 尝试从 frontmatter 提取
        title_match = re.search(r'^title:\s*(.+)$', organized_content, re.MULTILINE)
        if title_match:
            title = title_match.group(1).strip().strip('"\'')
            if title and len(title) > 2:
                return self._sanitize_title(title)
        
        # 尝试从第一个 # 标题提取
        h1_match = re.search(r'^#\s+(.+)$', organized_content, re.MULTILINE)
        if h1_match:
            title = h1_match.group(1).strip()
            if title and len(title) > 2:
                return self._sanitize_title(title)
        
        # 使用 LLM 生成文件名
        filename_prompt = get_filename_prompt(raw_text)
        generated = self.llm.generate(filename_prompt)
        return self._sanitize_title(generated.strip())
    
    def _sanitize_title(self, title: str) -> str:
        """清理标题，使其适合作为文件名"""
        # 移除不安全字符
        safe = re.sub(r'[<>:"/\\|?*\n\r]', '', title)
        # 移除首尾空格
        safe = safe.strip()
        # 限制长度
        if len(safe) > 50:
            safe = safe[:50]
        return safe or f"note_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    def _extract_metadata(self, content: str) -> Dict[str, Any]:
        """从整理后的内容中提取元数据"""
        metadata = {}
        
        # 提取 tags
        tags_match = re.search(r'^tags:\s*\[(.+)\]', content, re.MULTILINE)
        if tags_match:
            tags_str = tags_match.group(1)
            metadata["tags"] = [t.strip().strip('"\'') for t in tags_str.split(",")]
        
        # 提取关键概念（[[双链]]）
        links = re.findall(r'\[\[([^\]]+)\]\]', content)
        if links:
            metadata["links"] = list(set(links))
        
        return metadata
    
    def process_batch(self, texts: list[str]) -> list[ArchivistResult]:
        """
        批量处理多段文本
        
        Args:
            texts: 文本列表
        
        Returns:
            结果列表
        """
        return [self.process(text) for text in texts]


# 便捷函数
def archive_text(
    raw_text: str,
    vault_path: str,
    title: Optional[str] = None
) -> ArchivistResult:
    """
    便捷函数：快速将文本整理成笔记
    
    Args:
        raw_text: 原始文本
        vault_path: Vault 路径
        title: 建议的标题
    
    Returns:
        处理结果
    """
    archivist = Archivist(vault_path)
    return archivist.process(raw_text, title)


