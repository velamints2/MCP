import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def run(date: str = None, force: bool = False) -> str:
    """执行每日复盘技能"""
    try:
        from second_brain.workflows.reflector import Reflector
        from second_brain.config.settings import get_settings
        settings = get_settings()
        reflector = Reflector(vault_path=settings.vault_path)
        
        target_date = None
        if date:
            target_date = datetime.strptime(date, "%Y-%m-%d")
        else:
            target_date = datetime.now()
            
        logger.info(f"正在为 {target_date.strftime('%Y-%m-%d')} 生成复盘报告...")
        result = reflector.generate_daily_review(date=target_date, overwrite=force)
        
        if result.success:
            return f"✅ 每日复盘成功！生成路径: {result.file_path}"
        else:
            return f"❌ 复盘生成失败: {result.error}"

    except Exception as e:
        logger.error(f"daily-reflector 执行失败: {e}")
        return f"❌ 技能执行失败: {str(e)}"
