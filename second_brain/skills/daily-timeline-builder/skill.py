import logging
from second_brain.core.llm import get_llm

logger = logging.getLogger(__name__)

def run(logs: str) -> str:
    """执行时间轴生成逻辑"""
    if not logs:
        return "今日无数字足迹记录。"
        
    try:
        llm = get_llm()
        prompt = f"""分析以下原始数字足迹（Cognitive Stream），整理出一份小时级的时间轴。
要求：
1. 每个小时总结为一句简洁的话（例如：14:00 - 15:00 深入研究 RAG 架构的索引优化）。
2. 如果某小时内有多项活动，合并其核心主题。
3. 忽略无关痛痒的系统日志，保留有认知价值的行为。
4. 仅输出 Markdown 的列表格式。

原始记录：
{logs[:15000]}
"""
        return llm.generate(prompt, system_prompt="你是一个时间管理专家，擅长从杂乱日志中提取高效时间分布情况。")
    except Exception as e:
        logger.error(f"daily-timeline-builder 执行失败: {e}")
        return f"❌ 时间轴预测失败: {str(e)}"
