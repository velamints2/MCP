import logging
from typing import List, Dict
from second_brain.workflows.archivist import Archivist

logger = logging.getLogger(__name__)

def run(logs: str, vault_path: str) -> List[Dict[str, str]]:
    """执行知识蒸馏逻辑"""
    if not logs:
        return []
        
    try:
        # 1. 初始化 Archivist (不保存到 inbox，因为原始记录已在 daily note)
        archivist = Archivist(vault_path, also_save_to_inbox=False)
        
        # 2. 提取高价值片段 (深度 > 1500 字符)
        fragments = [f for f in logs.split("## 🧩") if len(f.strip()) > 1500]
        archived_notes = []
        
        for frag in fragments:
            # 3. 语义过滤：必须看起来像对话或结构化内容
            if "Source: Browser" in frag or "assistant" in frag.lower() or "###" in frag:
                logger.info(f"💎 正在蒸馏高价值片段 ({len(frag)} 字符)...")
                result = archivist.process(f"## 🧩 {frag}")
                if result.success:
                    archived_notes.append({
                        "title": result.title,
                        "path": str(result.file_path)
                    })
        
        return archived_notes
    except Exception as e:
        logger.error(f"knowledge-distiller 执行失败: {e}")
        return []
