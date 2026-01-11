import logging
from datetime import datetime
from typing import List, Dict, Any
from .schemas import CognitiveFragment
from .utils import detect_topic, generate_summary

logger = logging.getLogger(__name__)

class Preprocessor:
    """
    数据清洗层：标准化入库。
    """
    def normalize(self, records: List[Dict[str, Any]]) -> List[CognitiveFragment]:
        normalized = []
        for r in records:
            content = r.get("content", "").strip()
            if not content:
                continue
                
            try:
                dt_str = r.get("datetime")
                if isinstance(dt_str, str):
                    dt = datetime.fromisoformat(dt_str)
                else:
                    dt = datetime.now()
                
                fragment = CognitiveFragment(
                    source=r.get("source", "unknown"),
                    datetime=dt,
                    topic=detect_topic(content),
                    summary=generate_summary(content),
                    content=content
                )
                normalized.append(fragment)
            except Exception as e:
                logger.warning(f"标准化碎片失败: {e}")
                
        return normalized
