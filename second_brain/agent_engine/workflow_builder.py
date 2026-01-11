from typing import TypedDict, List, Dict, Any, Optional, Annotated
import operator
import logging
import json
from datetime import datetime
from langgraph.graph import StateGraph, END
from second_brain.agent_engine.experience_logger import ExperienceLogger

from .skills_hub import skills_hub # 引入新技能中心
from .tool_registry import tool_registry
from ..config.settings import settings

logger = logging.getLogger(__name__)

class AgentState(TypedDict):
    """
    影子员工引擎 - 核心状态容器 (AgentState)。
    记录任务从输入到最终产出的全生命周期信息。
    """
    # --- 输入与任务定义 ---
    original_task: str  # 用户原始指令
    persona_context: str # 长期记忆/人设
    
    # --- 规划与过程控制 ---
    plan: List[str]  # 任务步骤列表
    current_step_index: int  # 当前执行位置
    
    # --- 决策执行 ---
    # 选定的工具信息: {"name": "tool_name", "args": {...}}
    next_tool_to_use: Optional[Dict[str, Any]]
    
    # 执行历史: [{"tool": "name", "input": {...}, "output": "...", "status": "success"}]
    tool_execution_history: Annotated[List[Dict[str, Any]], operator.add]
    
    # --- 知识与上下文 ---
    accumulated_context: str
    
    # --- 最终状态 ---
    final_result: Optional[str]  # 任务总结或产出结果
    is_finished: bool  # 流程是否终结

class WorkflowBuilder:
    """
    基于 LangGraph 的任务流构建器。
    用于定义节点逻辑（规划、辅助、执行、反思）并连接成有向图。
    """
    
    def __init__(self, llm: Any, tool_registry: Any = None, memory_manager: Any = None):
        self.llm = llm
        self.tool_registry = tool_registry or tool_registry # 保留旧注册表
        self.skills_hub = skills_hub # 新技能 Hub
        self.experience_logger = ExperienceLogger()
        self.memory_manager = memory_manager 

    def _planner_node(self, state: AgentState):
        """规划节点：根据任务生成步骤，优先从 Skills Hub 获取技能"""
        logger.info(f"🧠 Planner: 分析任务 '{state['original_task']}'")
        
        # 1. 合并技能和旧工具描述
        skills_desc = "\n".join([f"- [Skill] {s.name}: {s.description}" for s in self.skills_hub.list_skills()])
        tools_desc = ""
        if self.tool_registry:
            tools_desc = "\n".join([f"- [Tool] {t.name}: {t.description}" for t in self.tool_registry.list_tools()])
        
        prompt = f"""
你是一个影子员工 (Shadow Employee)，正在执行任务: "{state['original_task']}"
你的人设:
{state['persona_context']}

你可以组合调用以下【技能】或【工具】执行任务:
{skills_desc}
{tools_desc}

请将任务分解为 1-3 个具体的步骤，并以 JSON 列表格式返回。
例如: ["搜索相关笔记", "填充Word合同模板"]
只返回核心 JSON 列表。
"""
        response = self.llm.generate(prompt)
        try:
            clean_json = response.strip()
            if "```" in clean_json:
                clean_json = clean_json.split("```")[1].replace("json", "").strip()
            plan = json.loads(clean_json)
        except:
            plan = ["分析需求", "执行操作"]
            
        return {"plan": plan, "current_step_index": 0}

    def _executor_node(self, state: AgentState):
        """执行节点：优先从 Skills Hub 执行"""
        idx = state["current_step_index"]
        plan = state["plan"]
        
        if idx >= len(plan):
            return {"is_finished": True}
            
        current_step = plan[idx]
        logger.info(f"🛠️ Executor: 执行步骤 [{idx+1}/{len(plan)}]: {current_step}")
        
        # 询问使用哪个 Skill 或 Tool
        skills_meta = self.skills_hub.get_skills_descriptions()
        tools_meta = []
        if self.tool_registry:
            tools_meta = [t.to_dict() for t in self.tool_registry.list_tools()]

        prompt = f"""
任务: {state['original_task']}
当前步骤: {current_step}
历史: {json.dumps(state['tool_execution_history'], ensure_ascii=False)}

可用技能包: {json.dumps(skills_meta, ensure_ascii=False)}
可用旧工具: {json.dumps(tools_meta, ensure_ascii=False)}

请决定下一步。以 JSON 格式返回: {{"type": "skill"|"tool", "name": "名称", "args": {{...}}}}
"""
        decision_raw = self.llm.generate(prompt)
        try:
            # 解析决策
            decision = json.loads(decision_raw.strip().strip("`").replace("json", ""))
            dtype = decision.get("type", "skill")
            name = decision.get("name")
            args = decision.get("args", {})
            
            result = "未执行"
            if dtype == "skill":
                skill = self.skills_hub.get_skill(name)
                if skill:
                    result = skill.run(**args)
                else:
                    result = f"错误: 技能 {name} 未找到"
            else:
                if self.tool_registry:
                    result = self.tool_registry.call_tool(name, **args)
                else:
                    result = "错误: 工具注册表未初始化"

            history_item = {
                "step": current_step,
                "tool": name,
                "called": name,
                "type": dtype,
                "output": str(result),
                "status": "success"
            }
        except Exception as e:
            history_item = {"step": current_step, "tool": "error", "called": "error", "output": str(e), "status": "failed"}

        return {
            "current_step_index": idx + 1,
            "tool_execution_history": [history_item],
            "accumulated_context": f"{state.get('accumulated_context', '')}\n- {current_step}: {history_item['output']}"
        }

    def _summarizer_node(self, state: AgentState):
        """总结节点：根据执行历史生成最终答案"""
        prompt = f"""
任务已执行完毕。
原始指令: {state['original_task']}
执行过程:
{state['accumulated_context']}

请根据以上过程，给用户一个最终的正式回复。
"""
        final_result = self.llm.generate(prompt)
        
        # 持久化到经验数据库
        self.experience_logger.log_task(
            task=state['original_task'],
            result=final_result,
            history=state['tool_execution_history'],
            success=True
        )
        
        return {"final_result": final_result, "is_finished": True}

    def _archivist_node(self, state: AgentState):
        """归档节点：自动采集当前对话上下文并存入 Obsidian"""
        logger.info("📚 Archivist: 自动采集并归档任务上下文...")
        try:
            from ..agent_engine.cognitive_stream_collector.collector import DataCollector
            from ..agent_engine.cognitive_stream_collector.preprocessor import Preprocessor
            from ..agent_engine.cognitive_stream_collector.archivist_adapter import ArchivistAdapter
            from ..workflows.archivist import Archivist
            
            # 1. 构建 Agent 任务的上下文
            agent_task_content = f"""
## 🤖 Shadow Employee Task Archive
**Original Task**: {state['original_task']}

**Execution Plan**: 
{json.dumps(state.get('plan', []), ensure_ascii=False, indent=2)}

**Execution History**: 
{json.dumps(state.get('tool_execution_history', []), ensure_ascii=False, indent=2)}

**Final Result**: 
{state.get('final_result', 'N/A')}
"""
            
            # 2. 采集浏览器/剪贴板数据
            collector = DataCollector()
            raw_data = []
            
            try:
                raw_data.extend(collector.collect_from_browser())
            except Exception as be:
                logger.warning(f"Browser collection warning: {be}")
            
            raw_data.extend(collector.collect_from_clipboard())
            
            # 3. 将 Agent 自身的任务也作为一个碎片加入
            raw_data.append({
                "source": "agent",
                "datetime": datetime.now().isoformat(),
                "content": agent_task_content
            })
            
            # 4. 标准化并注入每日笔记
            preproc = Preprocessor()
            processed = preproc.normalize(raw_data)
            
            if processed:
                # 记录到每日笔记（流水账）
                adapter = ArchivistAdapter(str(settings.vault_path))
                adapter.append_to_daily(processed)
                
                # 5. 核心增强：调用 Archivist Pipeline 进行智能整理（生成结构化笔记）
                # 组合所有内容作为一个大上下文进行整理
                full_context = agent_task_content + "\n\n"
                for item in processed:
                    if item.source == "browser":
                         full_context += f"--- Browser Activity ---\n{item.content}\n"
                
                logger.info("💎 正在启动任务深层蒸馏 (Archivist Pipeline)...")
                pipeline = Archivist(str(settings.vault_path), also_save_to_inbox=False)
                # 异步任务执行，建议标题使用原始任务
                pipeline.process(full_context, suggested_title=f"Task_{datetime.now().strftime('%H%M%S')}")
                
                logger.info(f"✅ Archivist: 已归档 {len(processed)} 条碎片，并已启动智能整理。")
            else:
                logger.warning("⚠️ Archivist: 未采集到任何上下文数据")
        
        except Exception as e:
            logger.error(f"❌ Archivist failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
        
        return {}

    def _router(self, state: AgentState):
        """决定下一步去向"""
        if state["current_step_index"] >= len(state.get("plan", [])):
            return "summarize"
        return "continue"

    def create_graph(self):
        """构建 LangGraph 状态图"""
        workflow = StateGraph(AgentState)
        
        workflow.add_node("planner", self._planner_node)
        workflow.add_node("executor", self._executor_node)
        workflow.add_node("summarizer", self._summarizer_node)
        workflow.add_node("archivist", self._archivist_node)
        
        workflow.set_entry_point("planner")
        workflow.add_edge("planner", "executor")
        
        workflow.add_conditional_edges(
            "executor",
            self._router,
            {
                "continue": "executor",
                "summarize": "summarizer",
            }
        )
        workflow.add_edge("summarizer", "archivist")
        workflow.add_edge("archivist", END)
        
        return workflow.compile()
