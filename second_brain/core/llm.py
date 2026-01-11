"""
LLM 初始化与调用模块

支持 OpenAI 兼容的 API（包括本地 LLM）
"""

import os
from typing import Optional, List
from dataclasses import dataclass

try:
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_core.output_parsers import StrOutputParser
    HAS_LANGCHAIN = True
except ImportError:
    HAS_LANGCHAIN = False
    # 创建 Mock 类以防导入失败时代码崩溃
    class ChatOpenAI:
        def __init__(self, *args, **kwargs):
            raise ImportError("请安装 langchain-openai 以使用 LLM 功能: pip install langchain-openai")
    
    class HumanMessage: pass
    class SystemMessage: pass
    class StrOutputParser: pass


@dataclass
class LLMConfig:
    """LLM 配置"""
    api_key: str
    base_url: str
    model: str = "gpt-4-turbo"
    temperature: float = 0.3
    max_tokens: int = 4000
    timeout: int = 120


class LLMClient:
    """
    LLM 客户端封装
    
    提供简洁的接口调用 LLM，支持：
    - 简单文本生成
    - 带系统提示的对话
    - 流式输出（可选）
    """
    
    def __init__(self, config: Optional[LLMConfig] = None):
        """
        初始化 LLM 客户端
        
        Args:
            config: LLM 配置，如果为 None 则从环境变量读取
        """
        if config is None:
            config = LLMConfig(
                api_key=os.getenv("OPENAI_API_KEY", ""),
                base_url=os.getenv("BASE_URL", "https://api.openai.com/v1"),
                model=os.getenv("MODEL", "gpt-4-turbo"),
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.3")),
                max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4000")),
            )
        
        self.config = config
        self._llm = self._create_llm()
        self._parser = StrOutputParser()
    
    def _create_llm(self) -> ChatOpenAI:
        """创建 LangChain ChatOpenAI 实例"""
        return ChatOpenAI(
            model=self.config.model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            timeout=self.config.timeout,
        )
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        生成文本响应
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示（可选）
        
        Returns:
            LLM 生成的文本
        """
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        
        response = self._llm.invoke(messages)
        return self._parser.invoke(response)
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        同步生成文本响应
        """
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        
        response = self._llm.invoke(messages)
        return self._parser.invoke(response)

    async def agenerate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        异步生成文本响应
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示（可选）
        
        Returns:
            LLM 生成的文本
        """
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        
        response = await self._llm.ainvoke(messages)
        return self._parser.invoke(response)
    
    def generate_with_chain(self, prompt_template: str, **kwargs) -> str:
        """
        使用 LangChain LCEL 链式调用
        
        Args:
            prompt_template: 带占位符的提示模板
            **kwargs: 模板变量
        
        Returns:
            生成的文本
        """
        from langchain_core.prompts import ChatPromptTemplate
        
        prompt = ChatPromptTemplate.from_template(prompt_template)
        chain = prompt | self._llm | self._parser
        return chain.invoke(kwargs)
    
    @property
    def llm(self) -> ChatOpenAI:
        """获取底层 LLM 实例（用于高级用法）"""
        return self._llm


# 便捷函数
_client: Optional[LLMClient] = None


def get_llm(config: Optional[LLMConfig] = None) -> LLMClient:
    """
    获取 LLM 客户端单例
    
    Args:
        config: 配置（仅首次调用时生效）
    
    Returns:
        LLMClient 实例
    """
    global _client
    if _client is None:
        _client = LLMClient(config)
    return _client


def reset_llm():
    """重置 LLM 客户端（用于测试）"""
    global _client
    _client = None


