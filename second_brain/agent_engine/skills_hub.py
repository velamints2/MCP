# second_brain/agent_engine/skills_hub.py
import logging
from pathlib import Path
from typing import Dict, List, Optional
from .skill_package import SkillPackage

logger = logging.getLogger(__name__)

class SkillsHub:
    """
    Skills Hub (技能仓库)：技能注册与管理中心。
    支持技能的热加载和动态发现。
    """
    def __init__(self, skills_dir: str = "second_brain/skills"):
        self.skills_base_dir = Path(skills_dir)
        self._skills: Dict[str, SkillPackage] = {}
        self.load_all_skills()

    def load_all_skills(self):
        """扫描目录加载所有技能包"""
        if not self.skills_base_dir.exists():
            self.skills_base_dir.mkdir(parents=True, exist_ok=True)
            
        for skill_path in self.skills_base_dir.iterdir():
            if skill_path.is_dir() and (skill_path / "SKILL.md").exists():
                try:
                    skill = SkillPackage(skill_path)
                    self._skills[skill.name] = skill
                    logger.info(f"✨ 技能已注册: {skill.name}")
                except Exception as e:
                    logger.error(f"注册技能 {skill_path.name} 失败: {e}")

    def get_skill(self, name: str) -> Optional[SkillPackage]:
        return self._skills.get(name)

    def list_skills(self) -> List[SkillPackage]:
        return list(self._skills.values())

    def get_skills_descriptions(self) -> List[dict]:
        """返回供 LLM 使用的格式化描述"""
        return [s.to_dict() for s in self._skills.values()]

# 单例
skills_hub = SkillsHub()
