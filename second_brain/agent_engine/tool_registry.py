# second_brain/agent_engine/tool_registry.py
import importlib
import inspect
import logging
import pkgutil
from pathlib import Path
from typing import Dict, List, Optional, Any, Type
from .base_tool import BaseTool

logger = logging.getLogger(__name__)

class ToolRegistry:
    """
    影子员工引擎 - 工具中央注册表。
    支持：
    1. 动态发现：自动扫描指定目录下的 BaseTool 子类。
    2. 自动注册：实例化并存储工具，管理其生命周期。
    3. 语义引导：为 LLM 提供结构化的工具描述。
    """
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._tool_classes: Dict[str, Type[BaseTool]] = {}

    def auto_discover_and_register(self, tools_dir: str):
        """
        自动发现指定包路径下的所有工具模块。
        
        参数:
            tools_dir: 包含定义了 BaseTool 子类的模块的包名 (如 'second_brain.agent_engine.tools')
        """
        try:
            package = importlib.import_module(tools_dir)
            for _, module_name, is_pkg in pkgutil.iter_modules(package.__path__):
                full_module_name = f"{tools_dir}.{module_name}"
                self._load_module(full_module_name)
            
            logger.info(f"✅ 注册表扫描完成，共加载了 {len(self._tools)} 个工具。")
        except Exception as e:
            logger.error(f"❌ 工具发现失败: {e}")

    def _load_module(self, module_name: str):
        """加载模块并识别 BaseTool 子类"""
        try:
            module = importlib.import_module(module_name)
            for name, obj in inspect.getmembers(module):
                # 检查是否是 BaseTool 的子类，且不是 BaseTool 本身
                if (inspect.isclass(obj) and 
                    issubclass(obj, BaseTool) and 
                    obj is not BaseTool):
                    
                    # 实例化工具 (S1 阶段暂不考虑复杂依赖注入)
                    try:
                        tool_instance = obj()
                        self.register(tool_instance)
                        logger.info(f"📦 已发现并注册工具: {tool_instance.name}")
                    except Exception as inst_e:
                        logger.error(f"❌ 工具类 {name} 实例化失败: {inst_e}")
                        import traceback
                        logger.error(traceback.format_exc())
        except Exception as e:
            logger.error(f"❌ 加载模块 {module_name} 出错: {e}")

    def register(self, tool: BaseTool):
        """手动注册一个工具实例"""
        if tool.name in self._tools:
            logger.warning(f"⚠️ 工具名称冲突: {tool.name} 已存在，将被覆盖。")
        self._tools[tool.name] = tool

    def get_tool(self, name: str) -> Optional[BaseTool]:
        """根据名称获取工具实例"""
        return self._tools.get(name)

    def get_all_tools(self) -> List[BaseTool]:
        """返回所有已注册的工具实例"""
        return list(self._tools.values())

    def list_tools(self) -> List[BaseTool]:
        """别名，返回所有已注册的工具实例"""
        return self.get_all_tools()

    def call_tool(self, name: str, **kwargs) -> Any:
        """调用指定名称的工具"""
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"工具 '{name}' 未找到")
        return tool.run(**kwargs)

    def get_tools_descriptions(self) -> List[Dict[str, str]]:
        """
        返回所有工具的摘要，用于 LLM 系统提示词。
        格式: [{"name": "...", "description": "..."}]
        """
        return [
            {"name": tool.name, "description": tool.description} 
            for tool in self._tools.values()
        ]

# 全局单例
tool_registry = ToolRegistry()
