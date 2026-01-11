"""
思想演化追踪器 - Thought Evolution Tracker
追踪用户对特定主题的思考随时间的变化
"""

import os
import json
from typing import Dict, List, Optional
from datetime import datetime
from collections import defaultdict
from ..core.llm import LLM
from ..config.prompts import get_thought_evolution_prompt


class ThoughtEvolutionTracker:
    """思想演化追踪器 - 分析思想的时间演变"""

    def __init__(self, llm: Optional[LLM] = None, vault_path: str = None):
        self.llm = llm or LLM()
        self.vault_path = vault_path or os.path.expanduser("~/.second_brain/vault")
        self.evolution_db_path = os.path.join(self.vault_path, "memory", "thought_evolution.json")

    def track_evolution(self, topic: str) -> str:
        """
        追踪某个主题的思想演化
        
        Args:
            topic: 要追踪的主题
            
        Returns:
            思想演化报告（Markdown格式）
        """
        # 收集历史相关笔记
        historical_notes = self._collect_topic_notes(topic)
        
        # 获取当前认知
        current_understanding = self._get_current_understanding(topic, historical_notes)
        
        # 生成演化分析
        prompt = get_thought_evolution_prompt(
            topic=topic,
            historical_notes=historical_notes,
            current_understanding=current_understanding
        )
        
        evolution_report = self.llm.generate(prompt)
        
        # 保存到演化数据库
        self._save_evolution_snapshot(topic, evolution_report)
        
        return evolution_report

    def _collect_topic_notes(self, topic: str) -> str:
        """收集与主题相关的所有历史笔记"""
        topic_notes = []
        
        # 搜索包含主题关键词的笔记
        for root, _, files in os.walk(self.vault_path):
            for file in files:
                if not file.endswith('.md'):
                    continue
                
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if topic.lower() in content.lower():
                            # 提取文件创建时间（从文件名或元数据）
                            created_time = self._extract_creation_time(file, content)
                            topic_notes.append({
                                "time": created_time,
                                "file": file,
                                "content": content[:1000]  # 限制长度
                            })
                except Exception:
                    continue
        
        # 按时间排序
        topic_notes.sort(key=lambda x: x['time'])
        
        # 格式化为文本
        formatted = []
        for note in topic_notes:
            formatted.append(f"\n### [{note['time']}] {note['file']}\n{note['content']}\n")
        
        return '\n'.join(formatted) if formatted else f"未找到关于'{topic}'的历史笔记"

    def _extract_creation_time(self, filename: str, content: str) -> str:
        """从文件名或内容中提取创建时间"""
        # 尝试从文件名提取日期（格式：YYYY-MM-DD）
        import re
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', filename)
        if date_match:
            return date_match.group(1)
        
        # 尝试从内容的 YAML front matter 提取
        if content.startswith('---'):
            lines = content.split('\n')
            for line in lines[1:10]:  # 前10行
                if 'created:' in line or 'date:' in line:
                    date_match = re.search(r'(\d{4}-\d{2}-\d{2})', line)
                    if date_match:
                        return date_match.group(1)
        
        return "未知日期"

    def _get_current_understanding(self, topic: str, historical_notes: str) -> str:
        """获取用户对主题的当前认知（最新理解）"""
        # 从最近的笔记中提取
        if not historical_notes:
            return f"暂无关于'{topic}'的当前认知记录"
        
        # 简单取最后一条笔记作为当前认知
        sections = historical_notes.split('###')
        if len(sections) > 1:
            return sections[-1]
        return historical_notes[:500]

    def _save_evolution_snapshot(self, topic: str, report: str):
        """保存思想演化快照"""
        try:
            os.makedirs(os.path.dirname(self.evolution_db_path), exist_ok=True)
            
            # 加载现有数据
            evolution_db = {}
            if os.path.exists(self.evolution_db_path):
                with open(self.evolution_db_path, 'r', encoding='utf-8') as f:
                    evolution_db = json.load(f)
            
            # 添加新快照
            if topic not in evolution_db:
                evolution_db[topic] = []
            
            evolution_db[topic].append({
                "timestamp": datetime.now().isoformat(),
                "report": report
            })
            
            # 保存
            with open(self.evolution_db_path, 'w', encoding='utf-8') as f:
                json.dump(evolution_db, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存演化快照失败: {e}")

    def compare_periods(self, topic: str, period1: str, period2: str) -> str:
        """
        比较两个时期对同一主题的认知差异
        
        Args:
            topic: 主题
            period1: 时期1（如 "2024-01"）
            period2: 时期2（如 "2024-06"）
            
        Returns:
            对比分析报告
        """
        compare_prompt = f"""
请对比用户在两个不同时期对主题"{topic}"的认知变化：

时期1 ({period1}): [从笔记中提取]
时期2 ({period2}): [从笔记中提取]

请分析：
1. 核心观点的变化
2. 理解深度的变化
3. 证据基础的变化
4. 情感态度的变化
5. 关键转折点

直接输出 Markdown 格式的对比报告。
"""
        return self.llm.generate(compare_prompt)

    def identify_cognitive_patterns(self) -> str:
        """识别用户的跨主题认知模式"""
        try:
            if not os.path.exists(self.evolution_db_path):
                return "暂无演化数据"
            
            with open(self.evolution_db_path, 'r', encoding='utf-8') as f:
                evolution_db = json.load(f)
            
            # 分析所有主题的演化模式
            pattern_prompt = f"""
基于用户对以下主题的思想演化记录，识别跨主题的认知模式：

主题列表: {list(evolution_db.keys())}

请分析：
1. 用户的学习模式（快速理解型 vs 循序渐进型）
2. 思维倾向（理论优先 vs 实践优先）
3. 认知风格（系统思考 vs 直觉判断）
4. 知识整合方式（孤立学习 vs 联系建立）

直接输出 Markdown 格式的模式分析报告。
"""
            return self.llm.generate(pattern_prompt)
        except Exception as e:
            return f"分析认知模式失败: {e}"


class BreakthroughDetector:
    """认知突破检测器 - 识别重要的认知转变时刻"""

    @staticmethod
    def detect_breakthrough_signals(content: str) -> List[str]:
        """检测内容中的认知突破信号词"""
        breakthrough_signals = [
            "突然明白", "恍然大悟", "原来如此", "关键在于",
            "本质是", "核心问题", "突破性", "范式转换",
            "重新理解", "改变了看法", "发现", "意识到",
            "aha moment", "breakthrough", "paradigm shift"
        ]
        
        detected = []
        content_lower = content.lower()
        for signal in breakthrough_signals:
            if signal in content_lower:
                detected.append(signal)
        
        return detected

    @staticmethod
    def is_significant_change(old_view: str, new_view: str) -> bool:
        """判断两个观点是否有显著差异"""
        # 简单的文本差异判断（可改进为语义相似度）
        overlap = len(set(old_view.split()) & set(new_view.split()))
        total = len(set(old_view.split()) | set(new_view.split()))
        similarity = overlap / total if total > 0 else 0
        return similarity < 0.5  # 相似度低于50%视为显著变化
