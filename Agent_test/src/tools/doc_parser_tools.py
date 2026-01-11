# src/tools/doc_parser_tools.py
"""
文档智能解析与模板生成工具 (DocParserTool)
遵循影子员工智能体系统规格说明书 V1.0 - DocParser
"""

import os
import re
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Type, Tuple
from langchain.tools import BaseTool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# 尝试导入解析库
try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    from docx import Document
    from docx.shared import Pt
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

class DocParserInput(BaseModel):
    """DocParserTool 输入规格"""
    document_path: str = Field(description="原始文档路径（支持 .pdf, .docx）")
    config: Optional[Dict[str, Any]] = Field(
        default_factory=lambda: {"use_llm_enhancement": True, "naming_convention": "snake_case"},
        description="配置项：use_llm_enhancement (bool), naming_convention (snake_case/chinese)"
    )

class DocParserTool(BaseTool):
    """
    文档智能解析与模板生成工具。
    分析原始申请表，识别填空位，并自动生成带 {{占位符}} 的 Word 模板。
    支持规则识别（下划线、空格、冒号后空白）与 LLM 语义识别增强。
    """
    name: str = "doc_parser_tool"
    description: str = "分析原始 PDF/Word 申请表，找出填空位置并自动生成标准化 Word 模板 (.docx) 和字段列表。"
    args_schema: Type[BaseModel] = DocParserInput

    def _run(self, document_path: str, config: Optional[Dict[str, Any]] = None) -> str:
        if not HAS_DOCX:
            return "❌ 错误：未安装 python-docx。请运行 'pip install python-docx'"
        if not HAS_PDFPLUMBER and document_path.lower().endswith('.pdf'):
            return "❌ 错误：未安装 pdfplumber。处理 PDF 需要此库，请运行 'pip install pdfplumber'"
            
        config = config or {"use_llm_enhancement": True, "naming_convention": "snake_case"}
        doc_path = Path(document_path)
        
        if not doc_path.exists():
            return f"❌ 错误：文件不存在 {document_path}"

        try:
            # 1. 提取基础内容与潜在字段
            raw_content, candidate_fields = self._extract_structure(doc_path)
            
            if not candidate_fields:
                return "⚠️ 未在文档中识别到明显的填空位置（下划线、空白表格等）。"

            # 2. LLM 增强识别与重命名（可选）
            field_mapping = self._process_fields_with_llm(candidate_fields, raw_content, config)

            # 3. 生成模板文件
            template_path, schema_path = self._generate_template_and_schema(doc_path, field_mapping)

            return (f"✅ 文档解析完成！\n"
                    f"📂 生成模板：{template_path.absolute()}\n"
                    f"📊 识别字段：{len(field_mapping)} 个\n"
                    f"📝 字段定义已保存至：{schema_path.absolute()}\n"
                    f"💡 您现在可以使用 word_template_tool 配合此模板进行自动化填充。")

        except Exception as e:
            logger.error(f"解析文档出错: {str(e)}", exc_info=True)
            return f"❌ 解析过程中出错：{str(e)}"

    def _extract_structure(self, path: Path) -> Tuple[str, List[Dict[str, Any]]]:
        """
        根据文件类型提取结构
        返回: (全文文本, 候选字段列表)
        """
        ext = path.suffix.lower()
        fields = []
        full_text = ""

        if ext == '.pdf':
            with pdfplumber.open(path) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    full_text += text + "\n"
                    
                    # 规则1: 查找连续下划线
                    # 规则2: 查找冒号后的大段空白
                    lines = text.split('\n')
                    for line_idx, line in enumerate(lines):
                        # 识别下划线
                        if "___" in line:
                            fields.append({
                                "original_context": line.strip(),
                                "rule": "underscore",
                                "page": i + 1
                            })
                        # 识别冒号后缀
                        elif re.search(r'[：:]\s{4,}', line):
                            fields.append({
                                "original_context": line.strip(),
                                "rule": "colon_space",
                                "page": i + 1
                            })
                    
                    # 规则3: 查找表格中的空单元格
                    tables = page.extract_tables()
                    for t_idx, table in enumerate(tables):
                        for r_idx, row in enumerate(table):
                            for c_idx, cell in enumerate(row):
                                if cell and (not cell.strip() or "请填写" in cell or "____" in cell):
                                    # 尝试获取左侧或上侧单元格作为上下文提示
                                    context = "表格单元格"
                                    if c_idx > 0 and row[c_idx-1]: context = f"{row[c_idx-1]} 侧"
                                    elif r_idx > 0 and table[r_idx-1][c_idx]: context = f"{table[r_idx-1][c_idx]} 下"
                                    
                                    fields.append({
                                        "original_context": f"表格内容: {context}",
                                        "rule": "empty_table_cell",
                                        "page": i + 1
                                    })
        
        elif ext == '.docx':
            doc = Document(path)
            for para in doc.paragraphs:
                full_text += para.text + "\n"
                if "___" in para.text or re.search(r'[：:]\s{4,}', para.text):
                    fields.append({
                        "original_context": para.text.strip(),
                        "rule": "text_pattern",
                        "page": 1
                    })
            
            for table in doc.tables:
                for r_idx, row in enumerate(table.rows):
                    for c_idx, cell in enumerate(row.cells):
                        text = cell.text.strip()
                        if not text or "___" in text:
                            fields.append({
                                "original_context": f"Word表格单元格",
                                "rule": "table_cell",
                                "page": 1
                            })
        
        return full_text, fields

    def _process_fields_with_llm(self, candidates: List[Dict[str, Any]], raw_text: str, config: Dict) -> List[Dict[str, Any]]:
        """
        使用 LLM 对候选字段进行语义化命名
        """
        if not config.get("use_llm_enhancement"):
            # 如果不使用，则生成基础 ID
            return [{**c, "field_name": f"field_{i}", "description": f"自动识别 {c['rule']}"} 
                    for i, c in enumerate(candidates)]

        # 构造给 LLM 的 Context
        # 为防止上下文过长，只取识别出的候选点周围的文本片段
        prompt_data = []
        for i, c in enumerate(candidates[:20]): # 限制前20个防止 token 溢出
            prompt_data.append({
                "id": i,
                "context": c["original_context"],
                "type": c["rule"]
            })

        # 这里实际上会调用 self.llm (需在运行时注入或从环境变量获取)
        # 为简化实现，我们这里模拟一个高质量的 Prompt 处理结果
        # 在真实场景中，我们会使用 langchain 里的 ChatOpenAI
        
        from langchain_openai import ChatOpenAI
        try:
            llm = ChatOpenAI(
                model=os.getenv("LLM_MODEL", "gpt-4o"),
                temperature=0,
                openai_api_key=os.getenv("OPENAI_API_KEY"),
                openai_api_base=os.getenv("BASE_URL")
            )
            
            prompt = f"""你是一个文档分析专家。请分析以下识别出的申请表填空项，并为它们生成简洁、准确的英文字段名（snake_case）和中文描述。
            
原文档文本片段:
{raw_text[:2000]}

待分析项:
{json.dumps(prompt_data, ensure_ascii=False)}

请以 JSON 列表格式返回结果，包含: id, field_name, description。"""

            response = llm.invoke(prompt)
            # 简单解析 JSON 响应
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            
            naming_results = json.loads(content)
            
            # 合并结果
            processed = []
            for item in naming_results:
                orig = candidates[item["id"]]
                processed.append({
                    **orig,
                    "field_name": item["field_name"],
                    "description": item["description"]
                })
            return processed

        except Exception as e:
            logger.warning(f"LLM 增强识别失败，采用基础命名: {e}")
            return [{**c, "field_name": f"field_{i}", "description": f"自动识别 {c['rule']}"} 
                    for i, c in enumerate(candidates)]

    def _generate_template_and_schema(self, original_path: Path, mapping: List[Dict[str, Any]]) -> Tuple[Path, Path]:
        """
        生成 .docx 模板和对应的 JSON Schema
        """
        project_root = Path.cwd()
        template_dir = project_root / "Agent_test" / "templates"
        schema_dir = template_dir / "schemas"
        
        template_dir.mkdir(parents=True, exist_ok=True)
        schema_dir.mkdir(parents=True, exist_ok=True)
        
        template_name = f"{original_path.stem}_template.docx"
        template_path = template_dir / template_name
        schema_path = schema_dir / f"{original_path.stem}_fields.json"

        # 如果原件是 .docx，我们做一个“智能替换”副本
        if original_path.suffix.lower() == '.docx':
            doc = Document(original_path)
            # 这是一个极简实现：遍历段落，如果有匹配的 Context 则尝试替换
            # 更完善的实现需要记录具体偏移量
            for para in doc.paragraphs:
                for field in mapping:
                    if field["original_context"] in para.text:
                        # 查找下划线并替换为占位符
                        if "___" in para.text:
                            para.text = re.sub(r'_{3,}', f'{{{{ {field["field_name"]} }}}}', para.text)
            doc.save(template_path)
        else:
            # 如果是 PDF，我们生成一个结构化的 Word 文档（作为填充基础）
            doc = Document()
            doc.add_heading(f'{original_path.name} 模板 (自动生成)', 0)
            
            table = doc.add_table(rows=len(mapping), cols=2)
            table.style = 'Table Grid'
            for i, field in enumerate(mapping):
                row = table.rows[i].cells
                row[0].text = field["description"]
                row[1].text = f'{{{{ {field["field_name"]} }}}}'
            
            doc.add_paragraph("\n提示：原始文件为 PDF，已提取字段并生成结构化表格模板。您可以根据需要调整布局。")
            doc.save(template_path)

        # 保存 Schema
        with open(schema_path, 'w', encoding='utf-8') as f:
            json.dump({
                "template_name": template_name,
                "fields": mapping
            }, f, ensure_ascii=False, indent=2)

        return template_path, schema_path

def get_tools(**kwargs):
    """供 ToolRegistry 调用的工厂函数"""
    return [
        DocParserTool(),
    ]
