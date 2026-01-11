# config/__init__.py
from second_brain.config.settings import Settings

# 获取单例配置（如果项目支持单例获取，否则直接初始化）
try:
    from second_brain.config.settings import get_settings
    _settings = get_settings()
except ImportError:
    _settings = Settings()

class Config:
    """配置管理类 (对 second_brain.Settings 的封装)"""

    OPENAI_API_KEY = _settings.openai_api_key
    OBSIDIAN_VAULT_PATH = _settings.vault_path
    OBSIDIAN_API_TOKEN = _settings.obsidian_api_token
    
    AGENT_NAME = _settings.agent_name
    AGENT_VERSION = _settings.agent_version
    
    LLM_MODEL = _settings.model
    LLM_TEMPERATURE = _settings.temperature
    LLM_MAX_TOKENS = _settings.max_tokens

    @classmethod
    def validate(cls):
        """验证必要配置"""
        # Settings 类在初始化时已经做了部分校验
        if not cls.OPENAI_API_KEY:
            raise ValueError("缺少必要环境变量: OPENAI_API_KEY")
        if not cls.OBSIDIAN_VAULT_PATH:
            raise ValueError("缺少必要环境变量: OBSIDIAN_VAULT_PATH")
        return True
