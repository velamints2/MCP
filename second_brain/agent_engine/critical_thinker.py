"""
批判性思考伙伴 - The Devil's Advocate
负责挑战假设、揭示盲点、提供对立视角
"""

import os
from typing import Dict, List, Optional
from datetime import datetime
from ..core.llm import LLM
from ..config.prompts import get_critical_thinking_prompt


class CriticalThinker:
    """批判性思考伙伴 - 挑战假设和揭示认知偏差"""

    def __init__(self, llm: Optional[LLM] = None, vault_path: str = None):
        self.llm = llm or LLM()
        self.vault_path = vault_path or os.path.expanduser("~/.second_brain/vault")
        self.bias_archive_path = os.path.join(self.vault_path, "memory", "bias_history.md")

    def analyze_daily_thinking(self, daily_note_path: str) -> str:
        """
        分析每日笔记中的认知偏差和思维盲点
        
        Args:
            daily_note_path: 每日笔记路径
            
        Returns:
            批判性思考分析结果（Markdown 格式）
        """
        # 读取每日笔记内容
        with open(daily_note_path, 'r', encoding='utf-8') as f:
            daily_content = f.read()
        
        # 提取决策记录
        decisions = self._extract_decisions(daily_content)
        
        # 获取历史认知偏差档案
        bias_history = self._get_bias_history()
        
        # 生成批判性分析
        prompt = get_critical_thinking_prompt(
            daily_content=daily_content,
            decisions=decisions,
            bias_history=bias_history
        )
        
        analysis = self.llm.generate(prompt)
        
        # 更新偏差档案
        self._update_bias_history(analysis)
        
        return analysis

    def _extract_decisions(self, content: str) -> str:
        """从内容中提取决策相关片段"""
        decision_keywords = ['决定', '选择', '决策', '计划', '打算', 'decide', 'choose', 'plan']
        lines = content.split('\n')
        decisions = []
        
        for i, line in enumerate(lines):
            if any(kw in line.lower() for kw in decision_keywords):
                # 提取前后各1行作为上下文
                context_start = max(0, i - 1)
                context_end = min(len(lines), i + 2)
                context = '\n'.join(lines[context_start:context_end])
                decisions.append(context)
        
        return '\n\n'.join(decisions) if decisions else "未发现明确决策记录"

    def _get_bias_history(self) -> str:
        """获取历史认知偏差档案"""
        try:
            if os.path.exists(self.bias_archive_path):
                with open(self.bias_archive_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 只返回最近7次的偏差记录
                    sections = content.split('## ')
                    recent = sections[-8:]  # 保留标题 + 最近7条
                    return '## '.join(recent)
        except Exception:
            pass
        return "暂无历史偏见档案"

    def _update_bias_history(self, new_analysis: str):
        """更新偏差历史档案"""
        try:
            os.makedirs(os.path.dirname(self.bias_archive_path), exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y-%m-%d")
            entry = f"\n## {timestamp} 偏差检测\n{new_analysis}\n"
            
            with open(self.bias_archive_path, 'a', encoding='utf-8') as f:
                f.write(entry)
        except Exception as e:
            print(f"更新偏差档案失败: {e}")

    def challenge_assumption(self, assumption: str) -> str:
        """
        对单个假设进行深度挑战
        
        Args:
            assumption: 需要挑战的假设陈述
            
        Returns:
            挑战性分析
        """
        challenge_prompt = f"""
作为批判性思考伙伴，请对以下假设进行深度挑战：

假设: {assumption}

请从以下角度分析：
1. 这个假设的反面证据是什么？
2. 如果这个假设是错的，会是什么原因？
3. 有没有替代性解释？
4. 这个假设受到了哪些认知偏差的影响？
5. 长期来看（5年后），这个假设还成立吗？

直接输出 Markdown 格式的分析，不要添加额外解释。
"""
        return self.llm.generate(challenge_prompt)


class BiasDetector:
    """认知偏差检测器 - 识别常见认知偏差"""

    COMMON_BIASES = {
        "确认偏误": ["只收集支持性证据", "忽略反面信息", "选择性关注"],
        "可得性偏差": ["高估容易想到的", "低估不明显的风险", "最近事件过度影响"],
        "沉没成本谬误": ["因已投入而坚持", "难以放弃失败项目"],
        "规划谬误": ["低估所需时间", "过度乐观估计", "忽视潜在障碍"],
        "锚定效应": ["过度依赖初始信息", "难以调整初始判断"],
        "幸存者偏差": ["只关注成功案例", "忽视失败样本"],
    }

    @classmethod
    def detect_patterns(cls, text: str) -> List[str]:
        """检测文本中可能存在的认知偏差模式"""
        detected = []
        text_lower = text.lower()
        
        for bias_name, patterns in cls.COMMON_BIASES.items():
            if any(pattern in text_lower for pattern in patterns):
                detected.append(bias_name)
        
        return detected
