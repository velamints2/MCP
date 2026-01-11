# second_brain/skills/archive-conversation-to-note/skill.py
import logging
from datetime import datetime
from second_brain.core.llm import get_llm
from second_brain.storage.obsidian import ObsidianStorage
from second_brain.config.settings import settings

logger = logging.getLogger(__name__)

def run(raw_text: str) -> str:
    """执行知识归档逻辑"""
    try:
        from pathlib import Path
        llm = get_llm()
        storage = ObsidianStorage(str(settings.vault_path))
        
        # 归档前确保 inbox 目录存在
        vault_path = Path(settings.vault_path)
        inbox_dir = vault_path / "inbox"
        inbox_dir.mkdir(parents=True, exist_ok=True)
        
        # 1. 调用 LLM 整理内容 (这里简化逻辑，实际应调用 Archivist 或其 Prompt)
        prompt = f"请将以下文本整理成 Obsidian 笔记格式:\n{raw_text}"
        refined_content = llm.generate(prompt)
        
        # 2. 提取标题或创建随机文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"note_{timestamp}.md"
        
        # 3. 保存
        save_path = f"inbox/{filename}"
        storage.write_note(save_path, refined_content)
        
        return f"✅ 对话已成功整理并归档至: {save_path}"
    except Exception as e:
        logger.error(f"archive-conversation-to-note 执行失败: {e}")
        return f"❌ 归档失败: {str(e)}"
