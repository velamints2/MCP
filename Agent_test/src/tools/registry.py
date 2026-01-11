# Agent_test/src/tools/registry.py
import importlib
import pkgutil
import logging
from typing import List, Dict, Any, Type
from langchain.tools import BaseTool

logger = logging.getLogger(__name__)

class ToolRegistry:
    """工具注册中心，支持动态加载和依赖注入"""
    
    def __init__(self):
        self._tools_factories = []
        self._instances = []

    def register_factory(self, factory_func):
        """注册一个工具工厂函数，该函数接收依赖项并返回工具列表"""
        self._tools_factories.append(factory_func)
        return factory_func

    def discover_tools(self, package_path: str):
        """
        自动发现指定包下的所有工具。
        约定：每个模块如果定义了 `get_tools` 函数，则会被调用。
        """
        package = importlib.import_module(package_path)
        for _, module_name, is_pkg in pkgutil.iter_modules(package.__path__):
            full_module_name = f"{package_path}.{module_name}"
            try:
                module = importlib.import_module(full_module_name)
                if hasattr(module, 'get_tools'):
                    logger.info(f"📦 发现工具模块: {full_module_name}")
                    self.register_factory(getattr(module, 'get_tools'))
            except Exception as e:
                logger.error(f"❌ 加载模块 {full_module_name} 失败: {e}")

    def get_all_tools(self, **dependencies) -> List[BaseTool]:
        """执行所有工厂函数，注入依赖项，获取最终的工具列表"""
        all_tools = []
        for factory in self._tools_factories:
            try:
                # 过滤工厂函数不支持的依赖参数
                import inspect
                sig = inspect.signature(factory)
                relevant_deps = {
                    k: v for k, v in dependencies.items() 
                    if k in sig.parameters
                }
                
                tools = factory(**relevant_deps)
                if isinstance(tools, list):
                    all_tools.extend(tools)
                else:
                    all_tools.append(tools)
            except Exception as e:
                logger.error(f"❌ 执行工具工厂 {factory.__name__} 失败: {e}")
        
        self._instances = all_tools
        return all_tools

# 全局单例
tool_registry = ToolRegistry()
