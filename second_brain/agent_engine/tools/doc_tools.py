# second_brain/agent_engine/tools/doc_tools.py
from ..base_tool import BaseTool
from typing import Dict, Any, Optional
import os
import logging
from pathlib import Path

try:
    from docxtpl import DocxTemplate
    HAS_DOCXTPL = True
except ImportError:
    HAS_DOCXTPL = False

logger = logging.getLogger(__name__)

class WordTemplateTool(BaseTool):
    """
    Word 模版填充工具。
    根据指定的模版文件和 JSON 数据，生成填充后的 Word 文档，保持格式不变。
    """
    name: str = "word_template_filler"
    description: str = "根据键值对数据填充 Word (.docx) 模版并保持原有格式。"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "template_path": {"type": "string", "description": "模版文件路径 (.docx)"},
            "output_path": {"type": "string", "description": "输出文件保存路径"},
            "data": {"type": "object", "description": "要填充的 JSON 数据键值对"}
        },
        "required": ["template_path", "output_path", "data"]
    }

    def run(self, template_path: str, output_path: str, data: Dict[str, Any]) -> str:
        if not HAS_DOCXTPL:
            return "错误: 未安装 docxtpl 库，请运行 pip install docxtpl"
        
        try:
            tpl = DocxTemplate(template_path)
            tpl.render(data)
            
            # 确保输出目录存在
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            tpl.save(output_path)
            
            return f"✅ 成功完成文档填充。模版: {template_path}, 产出: {output_path}"
        except Exception as e:
            logger.error(f"填充 Word 失败: {e}")
            return f"❌ 填充失败: {str(e)}"

class DocParserTool(BaseTool):
    """
    文档智能解析工具。
    解析 PDF 或 Word 文档内容，识别潜在的模版字段。
    """
    name: str = "doc_parser"
    description: str = "智能解析 PDF/Word 文档，提取结构化信息或识别模版变量。"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "要解析的文件路径"},
            "prompt": {"type": "string", "description": "（可选）解析指令，如 '提取所有表格'"}
        },
        "required": ["file_path"]
    }

    def run(self, file_path: str, prompt: Optional[str] = None) -> str:
        # TODO: 集成之前的 pdfplumber + LLM 逻辑
        return f"✅ 解析完成 (Mock): 识别到 5 个字段: {{'company_name', 'date', ...}}"
