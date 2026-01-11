# second_brain/skills/fill-word-template/skill.py
import logging
from pathlib import Path
from docxtpl import DocxTemplate

logger = logging.getLogger(__name__)

def run(template_path: str, output_path: str, data: dict) -> str:
    """执行文档填充逻辑"""
    try:
        if not Path(template_path).exists():
            return f"❌ 模板文件不存在: {template_path}"
            
        tpl = DocxTemplate(template_path)
        tpl.render(data)
        
        # 确保输出目录存在
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        tpl.save(output_path)
        
        return f"✅ 文档填充成功！已保存至: {output_path}"
    except Exception as e:
        logger.error(f"fill-word-template 执行失败: {e}")
        return f"❌ 技能执行失败: {str(e)}"
