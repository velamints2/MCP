import logging
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
from second_brain.config.settings import get_settings
from second_brain.core.llm import get_llm
from second_brain.storage.obsidian import ObsidianStorage

logger = logging.getLogger(__name__)

def run(action: str, content: str = "", task_id: str = None, status: str = None, activity_info: Dict[str, Any] = None) -> str:
    """执行任务生命周期管理逻辑"""
    settings = get_settings()
    vault_path = Path(settings.vault_path)
    tasks_dir = vault_path / "tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)
    
    storage = ObsidianStorage(str(vault_path))
    llm = get_llm()

    if action == "plan":
        return _handle_plan(content, tasks_dir, llm, storage)
    elif action == "update":
        return _handle_update(task_id, status, content, tasks_dir)
    elif action == "track":
        return _handle_track_activity(activity_info, tasks_dir, llm, storage)
    else:
        return f"❌ 未知操作: {action}"

def _handle_track_activity(info: Dict[str, Any], tasks_dir: Path, llm: Any, storage: ObsidianStorage) -> str:
    """根据屏幕活动自动记录任务时长和进度"""
    if not info:
        return "❌ 无有效活动信息"
    
    current_file = tasks_dir / "current_active.json"
    active_task = None
    if current_file.exists():
        try:
            active_task = json.loads(current_file.read_text(encoding="utf-8"))
        except:
            pass
    
    app = info.get("app", "")
    title = info.get("title", "")
    
    # 记录原始轨迹到轨迹日志 (可选)
    trace_log = tasks_dir / "activity_trace.jsonl"
    with open(trace_log, "a", encoding="utf-8") as f:
        f.write(json.dumps(info, ensure_ascii=False) + "\n")

    if not active_task:
        return f"👀 当前无活动任务。你在使用: [{app}] {title}"

    # 简单的匹配逻辑或交给 LLM 判定相似度
    # 这里先使用简单记录，累计到 active_task 的 MD 文件中
    task_id = active_task["id"]
    task_file = tasks_dir / f"{task_id}.md"
    
    if not task_file.exists():
        return f"⚠️ 活动任务文件 {task_id}.md 已被移除。"

    # 计算时长 (自上次记录以来的增量)
    now = datetime.now()
    last_time_str = active_task.get("last_track_time")
    duration_increment = 0
    
    if last_time_str:
        try:
            last_time = datetime.fromisoformat(last_time_str)
            # 认为如果间隔小于 10 分钟，则认为是连续工作
            diff = (now - last_time).total_seconds()
            if diff < 600:  # 10 分钟内视为连续
                duration_increment = diff
            # 如果超过 10 分钟，认为用户暂停了，不计入时长
        except:
            duration_increment = 60  # 默认 1 分钟
    else:
        # 首次追踪，从任务开始时间算起
        if "start_time" in active_task:
            try:
                start = datetime.fromisoformat(active_task["start_time"])
                diff = (now - start).total_seconds()
                if diff > 0 and diff < 3600:  # 小于 1 小时
                    duration_increment = diff
                else:
                    duration_increment = 60  # 默认 1 分钟
            except:
                duration_increment = 60
    
    # 更新 current_active.json
    active_task["last_track_time"] = now.isoformat()
    active_task["total_duration_sec"] = active_task.get("total_duration_sec", 0) + duration_increment
    current_file.write_text(json.dumps(active_task, ensure_ascii=False), encoding="utf-8")

    # 更新 Task Markdown 文件中的 Digital Footprints
    if duration_increment > 0 or not last_time_str:
        content = task_file.read_text(encoding="utf-8")
        if "## 执行记录 (Digital Footprints)" in content:
            record = f"- 🕒 {now.strftime('%H:%M:%S')} | 在 [{app}] 处理: {title}"
            if duration_increment > 0:
                record += f" (已累计: {int(active_task['total_duration_sec'] // 60)} 分钟)"
            
            # 为了防止文件过大，只保留最近的记录，或者定期整理
            parts = content.split("## 执行记录 (Digital Footprints)")
            new_content = parts[0] + "## 执行记录 (Digital Footprints)\n" + record + "\n" + parts[1].strip()
            task_file.write_text(new_content, encoding="utf-8")

    return f"🚀 正在追踪任务 [{active_task['title']}] | 应用: {app} | 已计时: {int(active_task['total_duration_sec'] // 60)} 分钟"

def _handle_plan(content: str, tasks_dir: Path, llm: Any, storage: ObsidianStorage) -> str:
    """将自然语言转化为结构化任务"""
    # 生成唯一的任务 ID 前缀，避免覆盖旧任务
    date_prefix = datetime.now().strftime('%m%d_%H%M')
    
    prompt = f"""分析用户今日的待办事项，并将其转化为结构化的任务列表。
输入: "{content}"

输出格式要求为 JSON 列表:
[
  {{"id": "task_{date_prefix}_1", "title": "任务标题", "priority": "high/medium/low", "details": "具体步骤"}}
]
请务必返回合法的 JSON。注意 id 必须使用 task_{date_prefix}_N 格式。
"""
    try:
        response = llm.generate(prompt)
        # 清理可能存在的 Markdown 代码块
        if "```json" in response:
            response = response.split("```json")[-1].split("```")[0].strip()
        elif "```" in response:
            response = response.split("```")[-1].split("```")[0].strip()
            
        tasks = json.loads(response)
        
        # 确保 ID 唯一
        for i, t in enumerate(tasks):
            if not t.get('id') or not t['id'].startswith(f'task_{date_prefix}'):
                t['id'] = f'task_{date_prefix}_{i+1}'
        
        results = []
        for t in tasks:
            t_id = t['id']
            t_title = t['title']
            t_content = f"""---
id: {t_id}
status: todo
created: {datetime.now().strftime('%Y-%m-%d %H:%M')}
priority: {t.get('priority', 'medium')}
tags: [task]
---

# {t_title}

## 任务详情
{t.get('details', '暂无细节')}

## 执行记录 (Digital Footprints)
<!-- 系统将自动在此处追加活动记录 -->
"""
            file_path = f"tasks/{t_id}.md"
            storage.write_note(file_path, t_content)
            results.append(f"[{t['priority'].upper()}] {t_title}")
            
        # 只在没有活动任务时设置新的活动任务
        current_file = tasks_dir / "current_active.json"
        if tasks and not current_file.exists():
            current = {"id": tasks[0]['id'], "title": tasks[0]['title'], "start_time": datetime.now().isoformat(), "total_duration_sec": 0}
            current_file.write_text(json.dumps(current, ensure_ascii=False), encoding="utf-8")

        return f"✅ 成功规划 {len(tasks)} 个任务：\n" + "\n".join(results)
    except Exception as e:
        logger.error(f"任务规划失败: {e}")
        return f"❌ 任务规划失败: {str(e)}"

def _handle_update(task_id: str, status: str, log_msg: str, tasks_dir: Path) -> str:
    """更新任务状态或追加日志"""
    if not task_id:
        # 如果没给 ID，尝试获取当前活动任务
        current_file = tasks_dir / "current_active.json"
        if current_file.exists():
            current = json.loads(current_file.read_text())
            task_id = current['id']
        else:
            return "❌ 未指定任务 ID，且当前无活动任务。"

    task_file = tasks_dir / f"{task_id}.md"
    if not task_file.exists():
        return f"❌ 任务文件 {task_id}.md 不存在。"

    content = task_file.read_text(encoding="utf-8")
    
    # 更新状态
    if status:
        import re
        content = re.sub(r'status: \w+', f'status: {status}', content)
        if status == "done":
            # 如果完成，清理活动任务文件
            current_file = tasks_dir / "current_active.json"
            if current_file.exists():
                current = json.loads(current_file.read_text())
                if current['id'] == task_id:
                    current_file.unlink()

    # 追加日志
    if log_msg:
        content += f"\n- {datetime.now().strftime('%H:%M')} {log_msg}"

    task_file.write_text(content, encoding="utf-8")
    return f"✅ 任务 {task_id} 已更新 (Status: {status or '保持不变'})"
