# src/tools/word_tools.py
"""
Word 模板智能填充工具 (WordTemplateTool)
遵循影子员工智能体系统规格说明书 V1.0
"""

import os
import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional, Type
from langchain.tools import BaseTool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

try:
    from docxtpl import DocxTemplate
    HAS_DOCXTPL = True
except ImportError:
    HAS_DOCXTPL = False
    logger.warning("⚠️ docxtpl 未安装，Word 文档功能不可用。")

class WordTemplateInput(BaseModel):
    """WordTemplateTool 输入规格"""
    template_name: str = Field(description="模板文件名（需放在 templates/ 目录下）")
    output_name: Optional[str] = Field(default=None, description="输出文件名（将保存在 output/ 目录下）")
    data: Dict[str, Any] = Field(description="要填充的数据字典（支持嵌套和列表）")

class WordTemplateTool(BaseTool):
    """
    智能 Word 模板填充工具。
    能够 100% 保留原模板格式，将数据注入占位符 {{ field_name }} 中。
    支持表格循环 {% for %} 和条件判断 {% if %}。
    """
    name: str = "word_template_tool"
    description: str = "自动化 Word 文档填充。输入模板名和数据，自动生成格式无损的文档。适用于合同、申报书、申请表等场景。"
    args_schema: Type[BaseModel] = WordTemplateInput

    def _run(self, template_name: str, data: Dict[str, Any], output_name: Optional[str] = None) -> str:
        if not HAS_DOCXTPL:
            return "❌ 错误：未安装 docxtpl。请运行 'pip install docxtpl'"
        
        project_root = Path.cwd()
        # 寻找 templates 目录
        possible_dirs = [
            project_root / "Agent_test" / "templates",
            project_root / "templates",
            Path(__file__).parent.parent / "templates"
        ]
        
        template_dir = None
        for d in possible_dirs:
            if d.exists():
                template_dir = d
                break
        
        if not template_dir:
            template_dir = project_root / "Agent_test" / "templates"
            template_dir.mkdir(parents=True, exist_ok=True)

        output_dir = project_root / "Agent_test" / "output"
        output_dir.mkdir(parents=True, exist_ok=True)

        template_path = template_dir / template_name
        
        if not template_path.exists():
            return f"❌ 错误：未找到模板文件 '{template_name}'。当前扫描目录：{template_dir}"

        try:
            # 确定输出文件名
            if not output_name:
                output_name = f"filled_{template_name}"
            output_path = output_dir / output_name

            # 加载渲染
            doc = DocxTemplate(template_path)
            doc.render(data)
            doc.save(output_path)
            
            return f"✅ 文档生成成功，保存路径：{output_path.absolute()}"

        except Exception as e:
            error_msg = f"❌ 渲染 Word 文档失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return error_msg

def get_tools(**kwargs):
    """供 ToolRegistry 调用的工厂函数"""
    return [
        WordTemplateTool(),
    ]
