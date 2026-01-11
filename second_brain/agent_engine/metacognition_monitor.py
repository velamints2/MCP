"""
元认知监控器 - Metacognition Monitor
监控和改善 AI 助手自身的思考质量
"""

import os
import json
from typing import Dict, List, Optional
from datetime import datetime
from ..core.llm import LLM
from ..config.prompts import get_metacognition_prompt


class MetacognitionMonitor:
    """元认知监控器 - 分析和改善AI思考质量"""

    def __init__(self, llm: Optional[LLM] = None, vault_path: str = None):
        self.llm = llm or LLM()
        self.vault_path = vault_path or os.path.expanduser("~/.second_brain/vault")
        self.log_path = os.path.join(self.vault_path, "memory", "metacognition_log.jsonl")

    def monitor_interaction(
        self,
        ai_response: str,
        user_question: str,
        context: str = ""
    ) -> str:
        """
        监控一次AI交互的质量
        
        Args:
            ai_response: AI的回答内容
            user_question: 用户的原始问题
            context: 交互上下文
            
        Returns:
            元认知分析报告（Markdown格式）
        """
        prompt = get_metacognition_prompt(
            ai_response=ai_response,
            user_question=user_question,
            context=context
        )
        
        analysis = self.llm.generate(prompt)
        
        # 记录到元认知日志
        self._log_analysis(user_question, ai_response, analysis)
        
        return analysis

    def _log_analysis(self, question: str, response: str, analysis: str):
        """记录元认知分析到日志文件"""
        try:
            os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
            
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "question": question[:200],  # 截断长问题
                "response": response[:500],  # 截断长回答
                "analysis": analysis,
                "quality_score": self._extract_quality_score(analysis)
            }
            
            with open(self.log_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        except Exception as e:
            print(f"记录元认知日志失败: {e}")

    def _extract_quality_score(self, analysis: str) -> Dict[str, int]:
        """从分析文本中提取质量评分"""
        dimensions = {
            "思考深度": 0,
            "创造性": 0,
            "实用性": 0,
            "个性化": 0,
            "认知多样性": 0
        }
        
        # 简单的启发式评分（后续可改进为结构化输出）
        for dimension in dimensions.keys():
            if dimension in analysis:
                if "优秀" in analysis or "很好" in analysis:
                    dimensions[dimension] = 5
                elif "良好" in analysis or "不错" in analysis:
                    dimensions[dimension] = 4
                elif "一般" in analysis or "尚可" in analysis:
                    dimensions[dimension] = 3
                else:
                    dimensions[dimension] = 2
        
        return dimensions

    def generate_improvement_report(self, days: int = 7) -> str:
        """
        生成改进报告
        
        Args:
            days: 分析最近几天的数据
            
        Returns:
            改进建议报告
        """
        recent_logs = self._load_recent_logs(days)
        
        if not recent_logs:
            return "暂无足够数据生成报告"
        
        # 统计质量趋势
        quality_trends = self._analyze_quality_trends(recent_logs)
        
        # 识别常见问题
        common_issues = self._identify_common_issues(recent_logs)
        
        report = f"""# 🧠 元认知改进报告

## 分析周期
最近 {days} 天，共 {len(recent_logs)} 次交互

## 质量趋势
{quality_trends}

## 常见问题模式
{common_issues}

## 改进建议优先级
1. **高优先级**: 提升思考深度（当前平均: {self._avg_score(recent_logs, '思考深度')}/5）
2. **中优先级**: 增强创造性（当前平均: {self._avg_score(recent_logs, '创造性')}/5）
3. **持续优化**: 保持实用性和个性化

## 下周行动计划
- [ ] 对每个回答增加"为什么"层面的分析
- [ ] 引入至少2种不同思维模型
- [ ] 追问用户3个澄清问题后再回答
"""
        return report

    def _load_recent_logs(self, days: int) -> List[Dict]:
        """加载最近N天的日志"""
        if not os.path.exists(self.log_path):
            return []
        
        recent_logs = []
        cutoff_date = datetime.now().timestamp() - (days * 86400)
        
        try:
            with open(self.log_path, 'r', encoding='utf-8') as f:
                for line in f:
                    log = json.loads(line)
                    log_time = datetime.fromisoformat(log['timestamp']).timestamp()
                    if log_time >= cutoff_date:
                        recent_logs.append(log)
        except Exception as e:
            print(f"加载日志失败: {e}")
        
        return recent_logs

    def _analyze_quality_trends(self, logs: List[Dict]) -> str:
        """分析质量趋势"""
        if not logs:
            return "无数据"
        
        dimensions = ["思考深度", "创造性", "实用性", "个性化", "认知多样性"]
        trends = []
        
        for dim in dimensions:
            scores = [log['quality_score'].get(dim, 0) for log in logs if 'quality_score' in log]
            if scores:
                avg = sum(scores) / len(scores)
                trends.append(f"- **{dim}**: {avg:.1f}/5")
        
        return '\n'.join(trends)

    def _identify_common_issues(self, logs: List[Dict]) -> str:
        """识别常见问题"""
        issues = []
        for log in logs:
            analysis = log.get('analysis', '')
            if '改进机会' in analysis:
                # 提取改进点
                lines = analysis.split('\n')
                for line in lines:
                    if '改进' in line or '不足' in line:
                        issues.append(line.strip())
        
        # 统计频次
        issue_counts = {}
        for issue in issues:
            issue_counts[issue] = issue_counts.get(issue, 0) + 1
        
        # 返回前5个最常见问题
        top_issues = sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        return '\n'.join([f"{i+1}. {issue} (出现{count}次)" for i, (issue, count) in enumerate(top_issues)])

    def _avg_score(self, logs: List[Dict], dimension: str) -> float:
        """计算某个维度的平均分"""
        scores = [log['quality_score'].get(dimension, 0) for log in logs if 'quality_score' in log]
        return sum(scores) / len(scores) if scores else 0
