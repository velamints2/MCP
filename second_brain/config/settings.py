"""
全局配置模块 - Second Brain Settings

管理所有配置项，包括：
- LLM 配置
- Obsidian Vault 路径
- 目录结构规范
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


@dataclass
class VaultStructure:
    """Obsidian Vault 目录结构规范"""
    inbox: str = "inbox"           # 原始对话、速记
    daily: str = "daily"           # 每日日报
    weekly: str = "weekly"         # 每周复盘
    notes: str = "notes"           # 结构化原子笔记
    memory: str = "memory"         # 长期记忆
    playbooks: str = "playbooks"   # 模板与 SOP
    tasks: str = "tasks"           # 任务追踪与生命周期管理


@dataclass
class MemoryFiles:
    """长期记忆文件名"""
    persona: str = "persona.md"        # 个人偏好
    principles: str = "principles.md"  # 原则
    glossary: str = "glossary.md"      # 术语表


@dataclass
class Settings:
    """全局配置"""
    
    # LLM 配置
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    base_url: str = field(default_factory=lambda: os.getenv("BASE_URL", "https://api.openai.com/v1"))
    model: str = field(default_factory=lambda: os.getenv("MODEL", os.getenv("LLM_MODEL", "gpt-4-turbo")))
    temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "4000"))
    
    # Agent 信息
    agent_name: str = "ProductivityAssistant"
    agent_version: str = "1.0.0"
    
    # Obsidian 配置
    vault_path: str = field(default_factory=lambda: os.getenv("OBSIDIAN_VAULT_PATH", ""))
    obsidian_api_token: str = field(default_factory=lambda: os.getenv("OBSIDIAN_API_TOKEN", ""))
    obsidian_api_port: int = 27124
    
    # Embedding 配置
    embed_backend: str = field(default_factory=lambda: os.getenv("EMBED_BACKEND", "st"))
    embed_model: str = field(default_factory=lambda: os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))
    faiss_dir: Optional[str] = field(default_factory=lambda: os.getenv("FAISS_DIR"))
    
    # 目录结构
    vault_structure: VaultStructure = field(default_factory=VaultStructure)
    memory_files: MemoryFiles = field(default_factory=MemoryFiles)
    
    def __post_init__(self):
        """初始化后处理"""
        if not self.vault_path:
            raise ValueError("OBSIDIAN_VAULT_PATH 环境变量未设置")
        
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY 环境变量未设置")
        
        # 设置默认 FAISS 目录 (避免放在 Vault 内部导致 Obsidian 卡顿)
        if not self.faiss_dir:
            self.faiss_dir = str(Path.cwd() / "faiss_index")
    
    @property
    def vault(self) -> Path:
        """返回 Vault 路径对象"""
        return Path(self.vault_path)
    
    def get_folder_path(self, folder_type: str) -> Path:
        """获取指定类型文件夹的完整路径"""
        folder_map = {
            "inbox": self.vault_structure.inbox,
            "daily": self.vault_structure.daily,
            "weekly": self.vault_structure.weekly,
            "notes": self.vault_structure.notes,
            "memory": self.vault_structure.memory,
            "playbooks": self.vault_structure.playbooks,
        }
        folder_name = folder_map.get(folder_type)
        if not folder_name:
            raise ValueError(f"Unknown folder type: {folder_type}")
        return self.vault / folder_name
    
    def get_memory_file_path(self, memory_type: str) -> Path:
        """获取长期记忆文件路径"""
        memory_map = {
            "persona": self.memory_files.persona,
            "principles": self.memory_files.principles,
            "glossary": self.memory_files.glossary,
        }
        filename = memory_map.get(memory_type)
        if not filename:
            raise ValueError(f"Unknown memory type: {memory_type}")
        return self.get_folder_path("memory") / filename
    
    def ensure_vault_structure(self):
        """确保 Vault 目录结构存在"""
        folders = [
            self.vault_structure.inbox,
            self.vault_structure.daily,
            self.vault_structure.weekly,
            self.vault_structure.notes,
            self.vault_structure.memory,
            self.vault_structure.playbooks,
        ]
        for folder in folders:
            folder_path = self.vault / folder
            folder_path.mkdir(parents=True, exist_ok=True)
        
        print(f"✅ Vault 目录结构已确保存在于: {self.vault}")
    
    def validate(self) -> bool:
        """验证配置有效性"""
        if not self.vault.exists():
            raise ValueError(f"Obsidian Vault 路径不存在: {self.vault}")
        return True


# 全局单例（可选使用）
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """获取全局配置单例"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings

# 便捷访问
settings = get_settings()





