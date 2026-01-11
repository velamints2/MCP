"""
思想连接者模块 - The Connector
负责发现笔记之间的异质连接和知识网络补全
"""

import os
from typing import List, Dict, Optional
from ..core.llm import LLM
from ..config.prompts import get_connection_builder_prompt


class ThoughtConnector:
    """思想连接者 - 发现异质思想连接"""

    def __init__(self, llm: Optional[LLM] = None, vault_path: str = None):
        self.llm = llm or LLM()
        self.vault_path = vault_path or os.path.expanduser("~/.second_brain/vault")

    def build_connections(self, new_note_path: str, related_notes_paths: List[str] = None) -> str:
        """
        为新笔记构建异质连接
        
        Args:
            new_note_path: 新笔记的文件路径
            related_notes_paths: 相关笔记的文件路径列表
            
        Returns:
            Markdown 格式的连接分析结果
        """
        # 读取新笔记内容
        with open(new_note_path, 'r', encoding='utf-8') as f:
            new_note_content = f.read()
        
        # 读取相关笔记摘要
        related_notes_summary = ""
        if related_notes_paths:
            for note_path in related_notes_paths[:5]:  # 限制前5条相关笔记
                try:
                    with open(note_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        # 提取前500字符作为摘要
                        title = os.path.basename(note_path).replace('.md', '')
                        summary = content[:500] + "..." if len(content) > 500 else content
                        related_notes_summary += f"\n### [[{title}]]\n{summary}\n"
                except Exception as e:
                    continue
        
        # 读取用户兴趣模式（从memory目录）
        user_interests = self._get_user_interests()
        
        # 调用 LLM 生成连接分析
        prompt = get_connection_builder_prompt(
            new_note=new_note_content,
            related_notes=related_notes_summary,
            user_interests=user_interests
        )
        
        connection_analysis = self.llm.generate(prompt)
        return connection_analysis

    def _get_user_interests(self) -> str:
        """获取用户兴趣模式档案"""
        interests_path = os.path.join(self.vault_path, "memory", "user_interests.md")
        try:
            if os.path.exists(interests_path):
                with open(interests_path, 'r', encoding='utf-8') as f:
                    return f.read()
        except Exception:
            pass
        return "暂无兴趣模式档案"

    def append_to_note(self, note_path: str, connections: str):
        """将连接分析追加到笔记末尾"""
        try:
            with open(note_path, 'a', encoding='utf-8') as f:
                f.write("\n\n---\n")
                f.write(f"\n{connections}\n")
        except Exception as e:
            print(f"追加连接分析失败: {e}")


class SemanticSearchEngine:
    """语义搜索引擎 - 为 ThoughtConnector 提供相关笔记"""

    def __init__(self, vault_path: str = None):
        self.vault_path = vault_path or os.path.expanduser("~/.second_brain/vault")

    def find_related_notes(self, query_note_path: str, top_k: int = 5) -> List[str]:
        """
        查找与给定笔记最相关的其他笔记
        
        Args:
            query_note_path: 查询笔记路径
            top_k: 返回前 k 个相关笔记
            
        Returns:
            相关笔记路径列表
        """
        # 简化版本：基于关键词匹配（后续可替换为向量检索）
        with open(query_note_path, 'r', encoding='utf-8') as f:
            query_content = f.read().lower()
        
        # 提取关键词（简单分词）
        keywords = set(query_content.split()[:50])  # 前50个词作为关键词
        
        related_notes = []
        for root, _, files in os.walk(self.vault_path):
            for file in files:
                if not file.endswith('.md'):
                    continue
                file_path = os.path.join(root, file)
                if file_path == query_note_path:
                    continue
                    
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read().lower()
                        # 计算关键词匹配度
                        matches = sum(1 for kw in keywords if kw in content)
                        if matches > 3:  # 至少匹配3个关键词
                            related_notes.append((file_path, matches))
                except Exception:
                    continue
        
        # 按匹配度排序
        related_notes.sort(key=lambda x: x[1], reverse=True)
        return [path for path, _ in related_notes[:top_k]]
