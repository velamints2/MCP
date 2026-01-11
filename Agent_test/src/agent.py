# src/agent.py
import asyncio
import logging
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from langchain.agents import AgentType, initialize_agent
from langchain.tools import BaseTool
from langchain.schema import SystemMessage
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory

from config import Config
from .mcp_client import MCPClient
from .tools.obsidian_tools import ObsidianVaultIndexer
from .tools.registry import tool_registry

logger = logging.getLogger(__name__)


class ProductivityAgent:
    """个人生产力智能体"""

    def __init__(self):
        self.config = Config
        self.config.validate()  # 验证配置

        # 初始化组件
        self.mcp_client = MCPClient()
        
        # 初始化 Obsidian 索引器（用于语义检索）
        faiss_dir = os.getenv("FAISS_DIR") or str(Path(self.config.OBSIDIAN_VAULT_PATH) / "faiss_index")
        self.vault_indexer = ObsidianVaultIndexer(
            vault_path=self.config.OBSIDIAN_VAULT_PATH,
            faiss_dir=faiss_dir,
            backend=os.getenv("EMBED_BACKEND", "st"),
            model=os.getenv("EMBED_MODEL")
        )
        self.vault_indexer.index_vault()
        
        self.llm = self._setup_llm()
        self.tools = self._setup_tools()
        self.memory = self._setup_memory()
        self.agent = self._setup_agent()

        self._initialized = False

    async def initialize(self):
        """异步初始化"""
        logger.info("🚀 初始化 ProductivityAgent...")

        # 连接MCP服务器
        await self.mcp_client.connect()

        if not self.mcp_client.is_connected:
            logger.warning("MCP服务器连接失败，部分功能可能不可用")

        self._initialized = True
        logger.info("✅ ProductivityAgent 初始化完成")

    def _setup_llm(self) -> ChatOpenAI:
        """设置LLM"""
        base_url = os.getenv("BASE_URL")
        return ChatOpenAI(
            model=self.config.LLM_MODEL,
            temperature=self.config.LLM_TEMPERATURE,
            openai_api_key=self.config.OPENAI_API_KEY,
            openai_api_base=base_url,
            timeout=30
        )

    def _setup_tools(self) -> List[BaseTool]:
        """设置工具列表（使用动态扫描机制）"""
        # 1. 自动发现工具 
        package_name = __package__ if __package__ else "src"
        tool_registry.discover_tools(f"{package_name}.tools")

        # 2. 注入依赖并获取工具列表
        tools = tool_registry.get_all_tools(
            vault_indexer=self.vault_indexer
        )

        logger.info(f"✅ 加载了 {len(tools)} 个工具")
        return tools

    def _setup_memory(self) -> ConversationBufferMemory:
        """设置记忆"""
        return ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            max_history=10
        )

    def _setup_agent(self):
        """设置Agent"""
        system_message = SystemMessage(content=self._get_system_prompt())

        try:
            return initialize_agent(
                tools=self.tools,
                llm=self.llm,
                agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
                memory=self.memory,
                verbose=True,
                handle_parsing_errors=True,
                agent_kwargs={"system_message": system_message}
            )
        except TypeError:
            # 某些版本不支持 agent_kwargs
            return initialize_agent(
                tools=self.tools,
                llm=self.llm,
                agent=AgentType.CHAT_CONVERSATIONAL_REACT_DESCRIPTION,
                memory=self.memory,
                verbose=True,
                handle_parsing_errors=True
            )

    def _get_system_prompt(self) -> str:
        """系统提示词"""
        return f"""
        你是一个个人生产力助手，名为{self.config.AGENT_NAME}，专门帮助用户管理Obsidian笔记和安排工作日程。

        你的能力包括：
        1. 📝 搜索和查找Obsidian笔记内容
        2. 📋 创建和组织笔记
        3. ✅ 管理待办任务
        4. 🗓️ 安排日历事件
        5. 📊 总结工作内容和进度

        工作流程指南：
        - 当用户描述工作时，主动询问细节（项目名称、截止日期、优先级）
        - 将复杂工作分解为具体可执行的任务
        - 在Obsidian中创建相应的笔记和待办事项
        - 帮助用户制定合理的日程安排
        - 定期总结工作进展并提供改进建议

        请保持专业、有条理、积极主动。根据用户需求推荐合适的工具和功能。

        当前时间: {datetime.now().strftime("%Y-%m-%d %H:%M")}
        Agent版本: {self.config.AGENT_VERSION}
        """

    async def process_request(self, user_input: str) -> str:
        """处理用户请求"""
        if not self._initialized:
            await self.initialize()

        try:
            # 使用LangChain Agent处理请求 - 兼容不同版本
            if hasattr(self.agent, "ainvoke"):
                response = await self.agent.ainvoke({"input": user_input})
                result = response.get("output", str(response))
            elif hasattr(self.agent, "arun"):
                result = await self.agent.arun(input=user_input)
            elif hasattr(self.agent, "invoke"):
                response = self.agent.invoke({"input": user_input})
                result = response.get("output", str(response))
            else:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(None, lambda: self.agent.run(input=user_input))

            # 记录交互日志
            logger.info(f"用户请求: {user_input[:100]}...")
            logger.info(f"Agent响应: {result[:100]}...")

            return result

        except Exception as e:
            error_msg = f"处理请求时出错: {str(e)}"
            logger.error(error_msg)
            return error_msg

    async def add_work_record(self, work_description: str) -> str:
        """记录工作内容"""
        prompt = f"""
        用户描述了以下工作内容：
        {work_description}

        请分析并执行以下操作：
        1. 识别工作类型和关键信息
        2. 提取主要任务点
        3. 在Obsidian中创建相应的笔记或任务
        4. 询问是否需要设置截止日期或提醒
        """
        return await self.process_request(prompt)

    async def schedule_tasks(self, tasks: List[str]) -> str:
        """安排任务日程"""
        task_list = "\n".join([f"- {task}" for task in tasks])
        prompt = f"""
        需要安排以下任务：
        {task_list}

        请帮助：
        1. 评估任务优先级和预估时间
        2. 建议日程安排
        3. 在日历中创建相应事件（如需要）
        4. 在Obsidian中创建任务列表
        """
        return await self.process_request(prompt)

    async def get_daily_summary(self) -> str:
        """获取今日总结"""
        today = datetime.now().strftime("%Y-%m-%d")
        prompt = f"""
        请帮我总结今天({today})的工作：
        1. 查看今天的笔记和任务
        2. 总结完成的工作
        3. 识别未完成的事项
        4. 为明天制定计划建议
        """
        return await self.process_request(prompt)

    def get_status(self) -> Dict[str, Any]:
        """获取Agent状态"""
        return {
            "initialized": self._initialized,
            "mcp_connected": self.mcp_client.is_connected,
            "tools_count": len(self.tools),
            "model": self.config.LLM_MODEL,
            "version": self.config.AGENT_VERSION
        }