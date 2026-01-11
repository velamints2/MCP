# second_brain/agent_engine/skill_package.py
import os
import importlib.util
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)

class SkillPackage:
    """
    Claude Skills 范式的技能包封装。
    负责解析 SKILL.md 并加载执行逻辑。
    """
    def __init__(self, skill_dir: Path):
        self.skill_dir = skill_dir
        self.name = skill_dir.name
        self.metadata: Dict[str, Any] = {}
        self.description = ""
        self.input_specification = ""
        self.rules = ""
        self.logic_module = None
        
        self._load()

    def _load(self):
        # 1. 解析 SKILL.md
        skill_md_path = self.skill_dir / "SKILL.md"
        if skill_md_path.exists():
            self._parse_md(skill_md_path.read_text())
        else:
            logger.warning(f"技能包 {self.name} 缺少 SKILL.md")

        # 2. 加载 skill.py (逻辑实现)
        logic_path = self.skill_dir / "skill.py"
        if logic_path.exists():
            try:
                spec = importlib.util.spec_from_file_location(f"skill_{self.name}", logic_path)
                self.logic_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(self.logic_module)
            except Exception as e:
                logger.error(f"加载技能 {self.name} 逻辑失败: {e}")

    def _parse_md(self, content: str):
        """简单的 Markdown 解析器提取核心段落"""
        import re
        
        # 提取元数据 (YAML 风格块或末尾)
        meta_match = re.search(r'category:\s*"(.*?)"', content)
        if meta_match:
            self.metadata['category'] = meta_match.group(1)
            
        # 提取描述
        desc_match = re.search(r'## 描述\n(.*?)\n##', content, re.DOTALL)
        if desc_match:
            self.description = desc_match.group(1).strip()
            
        # 提取输入规范
        input_match = re.search(r'## 前置条件与输入\n(.*?)\n##', content, re.DOTALL)
        if input_match:
            self.input_specification = input_match.group(1).strip()

    def run(self, **kwargs) -> Any:
        """执行技能"""
        if self.logic_module and hasattr(self.logic_module, 'run'):
            return self.logic_module.run(**kwargs)
        return f"技能 {self.name} 未实现 run 方法或缺少 skill.py"

    def to_dict(self) -> Dict[str, Any]:
        """供 LLM 参考的元数据"""
        return {
            "name": self.name,
            "description": self.description,
            "input_spec": self.input_specification,
            "category": self.metadata.get('category', 'unknown')
        }
