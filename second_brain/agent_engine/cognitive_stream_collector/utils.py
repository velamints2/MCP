import logging
from typing import Optional
from ...core.llm import get_llm

logger = logging.getLogger(__name__)

def detect_topic(text: str) -> str:
    """简单主题识别逻辑"""
    keywords = {
        "coding": ["python", "java", "code", "bug", "git", "commit", "review"],
        "meeting": ["discuss", "meeting", "sync", "call", "zoom"],
        "research": ["paper", "study", "research", "learn", "read"],
        "ops": ["server", "depoy", "docker", "ssh", "cluster", "gpu"],
        "life": ["food", "gym", "health", "hobby"]
    }
    
    text_lower = text.lower()
    for topic, kw_list in keywords.items():
        if any(kw in text_lower for kw in kw_list):
            return topic
    return "general"

def generate_summary(text: str) -> str:
    """使用 LLM 生成摘要或进行语义压缩"""
    try:
        llm = get_llm()
        prompt = f"请用一句话概括以下内容的要点（不超过30字）：\n\n{text}"
        summary = llm.generate(prompt)
        return summary.strip()
    except Exception as e:
        logger.warning(f"LLM 摘要生成失败: {e}")
        return text[:50] + ("..." if len(text) > 50 else "")
