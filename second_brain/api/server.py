# second_brain/api/server.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
import asyncio
import json
import logging
import uuid

# 导入现有引擎组件
from ..agent_engine.workflow_builder import WorkflowBuilder
from ..agent_engine.tool_registry import tool_registry 
from ..agent_engine.skills_hub import skills_hub # 引入技能 Hub
from ..agent_engine.experience_logger import ExperienceLogger
from ..core.llm import get_llm
from ..config.settings import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Shadow Employee API")

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化组件
exp_logger = ExperienceLogger()
llm = None
graph = None

# 全局后台状态
background_ingest_enabled = False
background_ingest_task = None
background_ingest_interval = 60  # 改为 1 分钟，保证时效性

async def background_ingest_loop():
    """周期性后台采集与屏幕监测循环"""
    global background_ingest_enabled
    import sys
    
    # 强制刷新日志
    print("🚀 Background monitoring loop started.", flush=True)
    sys.stdout.flush()
    logger.info("🚀 Background monitoring loop started.")
    
    print(f"DEBUG: background_ingest_enabled = {background_ingest_enabled}", flush=True)
    
    print("DEBUG: Importing DataCollector...", flush=True)
    from ..agent_engine.cognitive_stream_collector.collector import DataCollector
    print("DEBUG: Importing Preprocessor...", flush=True)
    from ..agent_engine.cognitive_stream_collector.preprocessor import Preprocessor
    print("DEBUG: Importing ArchivistAdapter...", flush=True)
    from ..agent_engine.cognitive_stream_collector.archivist_adapter import ArchivistAdapter
    
    print("DEBUG: Creating collector instance...", flush=True)
    collector = DataCollector()
    print("DEBUG: Creating preprocessor instance...", flush=True)
    preproc = Preprocessor()
    print("DEBUG: Creating archivist instance...", flush=True)
    archivist = ArchivistAdapter(str(settings.vault_path))
    
    print("DEBUG: Imports successful, entering loop...", flush=True)
    
    count = 0
    while background_ingest_enabled:
        print(f"DEBUG: Loop iteration {count}, enabled={background_ingest_enabled}", flush=True)
        try:
            print(f"🔄 Loop iteration {count} starting...", flush=True)
            # 1. 监测屏幕活动 (每 1 分钟执行一次)
            logger.info("🎬 Checking screen activity...")
            print("🎬 Checking screen activity...", flush=True)
            activity = collector.collect_active_activity()
            
            task_skill = skills_hub.get_skill("task-lifecycle-manager")
            if task_skill:
                result = task_skill.logic_module.run(action="track", activity_info=activity)
                logger.info(f"📍 Activity Track: {result}")

            # 2. 屏幕截图 + AI 分析（每 5 分钟执行一次）
            if count % 5 == 0:
                logger.info("📸 Capturing screenshot...")
                try:
                    screenshot_result = collector.capture_screenshot(analyze=True)
                    if screenshot_result.get("success"):
                        analysis = screenshot_result.get("analysis", "")
                        if analysis and "不可用" not in analysis and "失败" not in analysis:
                            # 将截图分析结果作为活动记录
                            screenshot_fragment = [{
                                "source": "screenshot",
                                "datetime": datetime.now().isoformat(),
                                "content": f"📸 屏幕快照分析:\n{analysis}\n\n📁 截图路径: {screenshot_result.get('path')}"
                            }]
                            processed = preproc.normalize(screenshot_fragment)
                            if processed:
                                archivist.append_to_daily(processed)
                                logger.info(f"✅ Screenshot analysis archived.")
                    
                    # 清理旧截图
                    collector.cleanup_old_screenshots(max_age_hours=24, max_count=50)
                except Exception as se:
                    logger.warning(f"Screenshot error: {se}")

            # 3. 采集重度内容（浏览器等，每 5 分钟执行一次）
            if count % 5 == 0:
                logger.info("🔄 Running heavy data collection (Browser/Clipboard)...")
                raw_data = []
                try:
                    raw_data.extend(collector.collect_from_browser())
                except Exception as be:
                    logger.warning(f"Background Browser collection error: {be}")
                
                raw_data.extend(collector.collect_from_clipboard())
                
                if raw_data:
                    processed = preproc.normalize(raw_data)
                    if processed:
                        archivist.append_to_daily(processed)
                        logger.info(f"✅ Background Ingest: Archived {len(processed)} items.")

            count += 1
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            logger.error(f"❌ Background monitor error: {e}\n{error_details}")
            print(f"❌ Background monitor error: {e}\n{error_details}", flush=True)
            
        # 等待设定的间隔
        await asyncio.sleep(background_ingest_interval)

@app.on_event("startup")
async def startup_event():
    global llm, graph
    logger.info("🚀 Starting Shadow Employee API...")
    
    # 1. 注册技能 (Claude Skills 范式)
    try:
        skills_hub.load_all_skills()
        logger.info(f"✨ Skills Hub loaded: {[s.name for s in skills_hub.list_skills()]}")
    except Exception as e:
        logger.error(f"❌ Failed to load skills hub: {e}")

    # 2. 注册旧工具 (兼容模式)
    try:
        tool_registry.auto_discover_and_register("second_brain.agent_engine.tools")
        logger.info(f"✅ Tools registered: {[t.name for t in tool_registry.list_tools()]}")
    except Exception as e:
        logger.error(f"❌ Failed to register tools: {e}")

    # 3. 初始化 LLM
    try:
        llm = get_llm()
        logger.info("✅ LLM initialized.")
    except Exception as e:
        logger.error(f"❌ Failed to initialize LLM: {e}")

    # 3. 构建 Graph
    try:
        builder = WorkflowBuilder(llm, tool_registry)
        graph = builder.create_graph()
        logger.info("✅ Workflow graph compiled.")
    except Exception as e:
        logger.error(f"❌ Failed to create graph: {e}")

class TaskRequest(BaseModel):
    task: str
    session_id: Optional[str] = None

class SkillRunRequest(BaseModel):
    skill_name: str
    args: Dict[str, Any] = {}

class TaskPlanRequest(BaseModel):
    content: str

class TaskUpdateRequest(BaseModel):
    task_id: str
    status: Optional[str] = None
    content: Optional[str] = ""

class ArchiveRequest(BaseModel):
    content: Optional[str] = None

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]

    async def send_message(self, message: dict, client_id: str):
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_json(message)
            except:
                pass

manager = ConnectionManager()

async def run_agent_task(task_id: str, client_id: str, task: str):
    """在后台运行 Agent 任务并通过 WS 发送更新"""
    try:
        # 读取 Persona
        persona_path = Path(settings.vault_path) / "memory" / "persona.md"
        persona = ""
        if persona_path.exists():
            persona = persona_path.read_text()
        
        await manager.send_message({"type": "status", "data": "🔄 正在解析任务..."}, client_id)
        
        # 初始化状态
        initial_state = {
            "original_task": task,
            "persona_context": persona,
            "plan": [],
            "current_step_index": 0,
            "tool_execution_history": [],
            "accumulated_context": "",
            "final_result": None,
            "is_finished": False,
            "next_tool_to_use": None
        }

        # 执行 Graph
        logger.info(f"🚀 Starting graph execution for task: {task_id}")
        for output in graph.stream(initial_state):
            # 将每个节点的输出实时发送给前端
            node_name = list(output.keys())[0]
            node_data = output[node_name]
            
            logger.info(f"📡 Sending node update: {node_name} to {client_id}")
            
            await manager.send_message({
                "type": "update",
                "node": node_name,
                "data": {
                    "plan": node_data.get("plan"),
                    "history": node_data.get("tool_execution_history"),
                    "final_result": node_data.get("final_result")
                }
            }, client_id)

        await manager.send_message({"type": "status", "data": "✅ 任务执行完成"}, client_id)
        logger.info(f"✅ Task {task_id} completed.")
        
    except Exception as e:
        logger.error(f"Error running agent: {e}")
        await manager.send_message({"type": "error", "data": str(e)}, client_id)

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.post("/api/agent/submit-task")
async def submit_task(request: TaskRequest, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    client_id = request.session_id or "default"
    background_tasks.add_task(run_agent_task, task_id, client_id, request.task)
    return {"task_id": task_id, "status": "queued"}

@app.get("/api/agent/tasks")
async def get_tasks():
    # 从 experience_logger 读取
    return {"tasks": []}

# --- 新增功能接口 ---

@app.get("/api/skills")
async def list_skills():
    """获取所有可用技能"""
    skills = skills_hub.list_skills()
    return {
        "skills": [
            {
                "name": s.name,
                "description": s.description,
                "version": getattr(s, 'version', '1.0.0'),
                "category": s.metadata.get('category', 'unknown')
            } for s in skills
        ]
    }

@app.post("/api/skills/run")
async def run_skill(request: SkillRunRequest):
    """手动运行特定技能"""
    skill = skills_hub.get_skill(request.skill_name)
    if not skill:
        return {"success": False, "error": f"Skill {request.skill_name} not found"}
    
    try:
        # 统一使用 logic_module.run 调用
        result = skill.logic_module.run(**request.args)
        return {"success": True, "result": result}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.post("/api/reflector/daily")
async def daily_review(background_tasks: BackgroundTasks, force: bool = False):
    """触发每日复盘"""
    # 由于 LLM 生成可能很慢（尤其是本地模型），我们使用后台任务
    # 但为了给前端反馈，我们可以先检查是否正在运行 (这里简化处理)
    
    def run_reflector():
        import traceback
        try:
            from ..workflows.reflector import Reflector
            reflector = Reflector(vault_path=settings.vault_path)
            reflector.generate_daily_review(overwrite=force)
            logger.info("✅ Daily review background task completed.")
        except Exception as e:
            logger.error(f"❌ Background Daily review failed: {e}\n{traceback.format_exc()}")

    background_tasks.add_task(run_reflector)
    return {"success": True, "message": "复盘任务已在后台启动，请稍后在 Obsidian 中查看。"}

@app.post("/api/ingest/status")
async def get_ingest_status():
    """获取后台采集状态"""
    global background_ingest_enabled, background_ingest_interval
    return {
        "enabled": background_ingest_enabled,
        "interval": background_ingest_interval
    }

@app.post("/api/ingest/toggle")
async def toggle_ingest(enabled: bool, interval: Optional[int] = None):
    """切换后台采集状态"""
    global background_ingest_enabled, background_ingest_task, background_ingest_interval
    
    if interval:
        background_ingest_interval = interval
        
    if enabled and not background_ingest_enabled:
        background_ingest_enabled = True
        background_ingest_task = asyncio.create_task(background_ingest_loop())
        logger.info("✅ Background ingestion enabled.")
    elif not enabled and background_ingest_enabled:
        background_ingest_enabled = False
        if background_ingest_task:
            background_ingest_task.cancel()
            background_ingest_task = None
        logger.info("🛑 Background ingestion disabled.")
        
    return {"success": True, "enabled": background_ingest_enabled}

@app.post("/api/ingest")
async def ingest_data(background_tasks: BackgroundTasks):
    """触发数据采集"""
    from ..agent_engine.cognitive_stream_collector.collector import DataCollector
    from ..agent_engine.cognitive_stream_collector.preprocessor import Preprocessor
    from ..agent_engine.cognitive_stream_collector.archivist_adapter import ArchivistAdapter
    
    def run_ingest():
        import traceback
        try:
            collector = DataCollector()
            preproc = Preprocessor()
            archivist = ArchivistAdapter(str(settings.vault_path))
            
            raw_data = []
            try:
                # 网页采集可能比较耗时
                raw_data.extend(collector.collect_from_browser())
            except Exception as be:
                logger.warning(f"Browser collect warning: {be}")
                
            raw_data.extend(collector.collect_from_clipboard())
            
            # 使用 normalize 而非 process_batch
            processed = preproc.normalize(raw_data)
            if processed:
                archivist.append_to_daily(processed)
                logger.info(f"✅ Ingest background task completed: {len(processed)} items.")
        except Exception as e:
            logger.error(f"❌ Background Ingest failed: {e}\n{traceback.format_exc()}")

    background_tasks.add_task(run_ingest)
    return {"success": True, "message": "采集任务已启动（后台处理中），请稍后查看每日笔记。"}

@app.post("/api/archive")
async def archivist_distill(background_tasks: BackgroundTasks, request: ArchiveRequest):
    """触发长内容智能整理（蒸馏）"""
    from ..workflows.archivist import Archivist
    from ..agent_engine.cognitive_stream_collector.collector import DataCollector
    
    def run_distill():
        try:
            archivist = Archivist(str(settings.vault_path))
            target_content = request.content
            
            # 如果没传内容，主动去浏览器抓一次
            if not target_content:
                collector = DataCollector()
                browser_data = collector.collect_from_browser()
                if browser_data:
                    # 取最长的一个（通常是当前活跃的对话）
                    target_content = max(browser_data, key=lambda x: len(x['content']))['content']
            
            if target_content:
                logger.info(f"🚀 正在对 {len(target_content)} 字符进行智能整理...")
                result = archivist.process(target_content)
                if result.success:
                    logger.info(f"✅ 智能整理完成: {result.title}")
                else:
                    logger.error(f"❌ 智能整理失败: {result.error}")
            else:
                logger.warning("⚠️ 智能整理失败: 未找到有效内容")
        except Exception as e:
            logger.error(f"❌ Background Distill failed: {e}")

    background_tasks.add_task(run_distill)
    return {"success": True, "message": "智能整理任务已启动（后台处理中），完成后将存入 notes/ 目录。"}

@app.post("/api/screenshot")
async def capture_screenshot(analyze: bool = True):
    """手动触发屏幕截图"""
    from ..agent_engine.cognitive_stream_collector.collector import DataCollector
    
    collector = DataCollector()
    result = collector.capture_screenshot(analyze=analyze)
    
    if result.get("success"):
        return {
            "success": True,
            "path": result.get("path"),
            "analysis": result.get("analysis", ""),
            "timestamp": result.get("timestamp")
        }
    else:
        return {"success": False, "error": result.get("error", "截图失败")}

@app.get("/api/screenshots")
async def list_screenshots(limit: int = 20):
    """列出最近的截图"""
    from pathlib import Path
    
    save_dir = Path.home() / ".second_brain" / "screenshots"
    if not save_dir.exists():
        return {"success": True, "screenshots": []}
    
    screenshots = sorted(save_dir.glob("screen_*.png"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    
    result = []
    for s in screenshots:
        result.append({
            "path": str(s),
            "filename": s.name,
            "size_kb": round(s.stat().st_size / 1024, 1),
            "created": datetime.fromtimestamp(s.stat().st_mtime).isoformat()
        })
    
    return {"success": True, "screenshots": result, "total": len(result)}

@app.post("/api/tasks/plan")
async def plan_tasks(request: TaskPlanRequest):
    """规划新任务"""
    skill = skills_hub.get_skill("task-lifecycle-manager")
    if not skill:
        return {"success": False, "error": "Task skill not found"}
    
    result = skill.logic_module.run(action="plan", content=request.content)
    return {"success": "✅" in result, "result": result}

@app.post("/api/tasks/update")
async def update_task(request: TaskUpdateRequest):
    """更新任务状态"""
    skill = skills_hub.get_skill("task-lifecycle-manager")
    if not skill:
        return {"success": False, "error": "Task skill not found"}
    
    result = skill.logic_module.run(
        action="update", 
        task_id=request.task_id, 
        status=request.status, 
        content=request.content
    )
    return {"success": "✅" in result, "result": result}

@app.get("/api/tasks/active")
async def get_active_task():
    """获取当前活动任务及时长"""
    import json
    from pathlib import Path
    
    tasks_dir = Path(settings.vault_path) / "tasks"
    current_file = tasks_dir / "current_active.json"
    
    if not current_file.exists():
        return {"success": True, "active_task": None, "message": "当前无活动任务"}
    
    try:
        data = json.loads(current_file.read_text(encoding="utf-8"))
        total_min = int(data.get("total_duration_sec", 0) // 60)
        return {
            "success": True, 
            "active_task": {
                "id": data.get("id"),
                "title": data.get("title"),
                "start_time": data.get("start_time"),
                "total_minutes": total_min,
                "last_track": data.get("last_track_time")
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.get("/api/tasks/list")
async def list_tasks():
    """列出所有任务及其状态"""
    import re
    from pathlib import Path
    
    tasks_dir = Path(settings.vault_path) / "tasks"
    if not tasks_dir.exists():
        return {"success": True, "tasks": []}
    
    tasks = []
    for f in tasks_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        # 提取 frontmatter
        status_match = re.search(r'status:\s*(\w+)', content)
        title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        priority_match = re.search(r'priority:\s*(\w+)', content)
        
        tasks.append({
            "id": f.stem,
            "title": title_match.group(1) if title_match else f.stem,
            "status": status_match.group(1) if status_match else "unknown",
            "priority": priority_match.group(1) if priority_match else "medium"
        })
    
    return {"success": True, "tasks": tasks}

@app.get("/api/tasks/activity-trace")
async def get_activity_trace(limit: int = 50):
    """获取最近的屏幕活动轨迹"""
    import json
    from pathlib import Path
    
    trace_file = Path(settings.vault_path) / "tasks" / "activity_trace.jsonl"
    if not trace_file.exists():
        return {"success": True, "trace": [], "message": "暂无活动记录"}
    
    lines = trace_file.read_text(encoding="utf-8").strip().split("\n")
    recent = lines[-limit:] if len(lines) > limit else lines
    trace = [json.loads(line) for line in recent if line.strip()]
    
    return {"success": True, "trace": trace}

@app.get("/api/agent/logs")
async def get_agent_logs(date: str = None):
    """获取指定日期的 Agent 执行日志和对话记录"""
    try:
        from ..agent_engine.log_parser import AgentLogParser
        from datetime import datetime
        
        # 默认使用当前日期
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        # 验证日期格式
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return {"success": False, "error": "Invalid date format. Use YYYY-MM-DD"}
        
        # 解析日志
        parser = AgentLogParser(str(settings.vault_path))
        result = parser.parse_daily_log(date)
        
        if result["success"]:
            logger.info(f"✅ Successfully parsed logs for {date}")
        else:
            logger.warning(f"⚠️ Failed to parse logs for {date}: {result.get('error')}")
        
        return result
    except Exception as e:
        logger.error(f"Error fetching agent logs: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return {
            "success": False,
            "error": str(e),
            "agentLogs": [],
            "conversationLogs": [],
            "summary": {}
        }

@app.websocket("/ws/agent/stream/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    try:
        while True:
            # 设置接收超时为 60 秒，防止连接永久挂起
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=55.0)
                # 接收前端指令
                logger.info(f"Received from client {client_id}: {data}")
            except asyncio.TimeoutError:
                # 心跳机制：定期发送 ping 保活连接
                try:
                    await manager.send_message({
                        "type": "ping",
                        "timestamp": asyncio.get_event_loop().time()
                    }, client_id)
                    logger.debug(f"Sent heartbeat to client {client_id}")
                except Exception as e:
                    logger.warning(f"Failed to send heartbeat to {client_id}: {e}")
                    break
    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected")
        manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error for {client_id}: {e}")
        manager.disconnect(client_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
