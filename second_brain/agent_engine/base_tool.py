# second_brain/agent_engine/base_tool.py
from abc import ABC, abstractmethod
from typing import Any, Optional, Type
import json
import logging
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class ToolInputSchema(BaseModel):
    """工具输入参数的 JSON Schema 模型。
    每个具体工具应继承此类并定义其参数。
    """
    pass

class BaseTool(ABC):
    """
    影子员工引擎 - 所有工具的抽象基类。
    遵循标准化契约，确保可被 ToolRegistry 发现并被 LangGraph 调度。
    """
    
    name: str = Field(..., description="工具的唯一标识符，建议使用 snake_case")
    description: str = Field(..., description="工具功能的清晰描述，供 LLM 决策使用")
    input_schema: Optional[Type[BaseModel]] = None
    
    def __init__(self, **kwargs):
        """
        初始化工具，可注入配置（如 API 密钥、数据库连接等）。
        """
        self.config = kwargs
        
    @abstractmethod
    def run(self, **kwargs) -> str:
        """
        执行工具的核心同步方法。
        参数以解包后的字典形式传入，需符合 input_schema 定义。
        """
        pass

    async def arun(self, **kwargs) -> str:
        """
        执行工具的异步方法（可选覆盖）。
        默认通过 run 方法的阻塞调用实现，复杂 I/O 工具应覆盖此方法。
        """
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: self.run(**kwargs))

    def to_dict(self) -> dict:
        """返回工具的元数据描述，供 LLM 参考。"""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters if hasattr(self, 'parameters') else {}
        }

    def validate_and_run(self, input_data: Any) -> str:
        """
        带验证的执行入口。
        """
        try:
            if isinstance(input_data, str):
                input_dict = json.loads(input_data)
            else:
                input_dict = input_data

            if self.input_schema:
                validated_input = self.input_schema(**input_dict)
                return self.run(**validated_input.dict())
            return self.run(**input_dict)
        except Exception as e:
            error_msg = f"❌ 工具 [{self.name}] 执行失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return error_msg
