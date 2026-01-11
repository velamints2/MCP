"""
Pipeline 2: The Reflector (每日复盘)

核心功能：生成每日/每周复盘报告
增强功能：集成批判性思考伙伴和元认知监控

流程：
1. 扫描今日 inbox 内容
2. 扫描今日创建/修改的 notes
3. 读取长期记忆 (memory/)
4. 调用 LLM 生成复盘报告
5. 【新增】批判性思考分析
6. 【新增】元认知质量监控
7. 写入 daily/ 目录
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from ..config.prompts import get_daily_review_prompt, WEEKLY_REVIEW_PROMPT
from ..core.llm import LLMClient, get_llm
from ..storage.obsidian import ObsidianStorage
from ..storage.vault_scanner import VaultScanner, FileInfo
from ..agent_engine.skills_hub import skills_hub

# 导入新增强模块
try:
    from ..agent_engine.critical_thinker import CriticalThinker
    from ..agent_engine.metacognition_monitor import MetacognitionMonitor
except ImportError:
    CriticalThinker = None
    MetacognitionMonitor = None


@dataclass
class ReflectorResult:
    """Reflector 处理结果"""
    success: bool
    date: str
    file_path: Optional[Path]
    content: str
    stats: Dict[str, Any]
    error: Optional[str] = None


class Reflector:
    """
    The Reflector - 每日复盘 Pipeline
    增强功能：批判性思考 + 元认知监控
    """
    
    def __init__(
        self,
        vault_path: str,
        llm_client: Optional[LLMClient] = None,
        output_folder: str = "daily",
        enable_critical_thinking: bool = True,
        enable_metacognition: bool = True
    ):
        """
        初始化 Reflector
        """
        self.vault_path = Path(vault_path)
        self.storage = ObsidianStorage(vault_path)
        self.scanner = VaultScanner(vault_path)
        self.llm = llm_client or get_llm()
        self.output_folder = output_folder
        self.playbook_path = self.vault_path / "playbooks"
        
        # 初始化增强模块
        self.enable_critical_thinking = enable_critical_thinking
        self.enable_metacognition = enable_metacognition
        
        if CriticalThinker and enable_critical_thinking:
            try:
                self.critical_thinker = CriticalThinker(vault_path=str(vault_path))
                print("✅ 批判性思考伙伴已启用")
            except Exception as e:
                print(f"⚠️ 批判性思考伙伴初始化失败: {e}")
                self.critical_thinker = None
        else:
            self.critical_thinker = None
        
        if MetacognitionMonitor and enable_metacognition:
            try:
                self.metacognition = MetacognitionMonitor(vault_path=str(vault_path))
                print("✅ 元认知监控器已启用")
            except Exception as e:
                print(f"⚠️ 元认知监控器初始化失败: {e}")
                self.metacognition = None
        else:
            self.metacognition = None

    def _get_template(self, template_name: str, default_prompt: str) -> str:
        """从 playbooks 目录加载模板，如果不存在则使用默认 prompt"""
        template_file = self.playbook_path / f"{template_name}_template.md"
        if template_file.exists():
            try:
                print(f"INFO: 使用自定义模板: {template_file}")
                return template_file.read_text(encoding="utf-8")
            except Exception as e:
                print(f"WARNING: 读取模板失败: {e}，将使用默认 Prompt")
        return default_prompt
    
    def generate_daily_review(
        self,
        date: Optional[datetime] = None,
        overwrite: bool = True
    ) -> ReflectorResult:
        """
        生成每日复盘报告
        
        Args:
            date: 目标日期（默认今天）
            overwrite: 是否覆盖已存在的报告
        
        Returns:
            ReflectorResult 对象
        """
        if date is None:
            date = datetime.now()
        
        date_str = date.strftime("%Y-%m-%d")
        
        try:
            # Step 1: 收集数据
            inputs = self.scanner.get_daily_summary_inputs(date)
            
            # Step 1.5: [Skill-Integrated] 认知蒸馏：使用标准化技能
            timeline = ""
            distilled_notes = []
            
            if inputs["daily_note_content"]:
                # 调用 daily-timeline-builder 技能
                timeline_skill = skills_hub.get_skill("daily-timeline-builder")
                if timeline_skill:
                    timeline = timeline_skill.logic_module.run(logs=inputs["daily_note_content"])
                
                # 调用 knowledge-distiller 技能
                distill_skill = skills_hub.get_skill("knowledge-distiller")
                if distill_skill:
                    distilled_notes = distill_skill.logic_module.run(
                        logs=inputs["daily_note_content"], 
                        vault_path=str(self.vault_path)
                    )

            # Step 1.6: [Task Lifecycle] 自动转化完成的任务为 SOP
            distilled_sops = self._distill_sops_from_tasks(inputs["raw_files"].get("tasks", []))

            # Step 2: 调用 LLM 生成复盘
            # 将生成的 timeline 和 task_content 注入到 LLM
            modified_daily_content = f"## 📅 今日时间轴\n{timeline}\n\n## 📋 今日任务进展\n{inputs['task_content']}\n\n## 📝 详细记录\n{inputs['daily_note_content']}"
            
            review_content = self._generate_review_with_llm(
                date=date_str,
                inbox_content=inputs["inbox_content"],
                notes_content=inputs["notes_content"],
                memory_content=inputs["memory_content"],
                daily_note_content=modified_daily_content
            )

            # Step 2.6: 注入自动生成的知识笔记和 SOP 链接
            if distilled_notes or distilled_sops:
                distilled_section = "\n\n## 💎 自动蒸馏生成的资产\n"
                for note in distilled_notes:
                    distilled_section += f"- [[{note['title']}]] (知识笔记)\n"
                for sop in distilled_sops:
                    distilled_section += f"- [[{sop['title']}]] (新 SOP/Playbook)\n"
                
                # 插入到生成的内容中
                if "## 🎯 今日概览" in review_content:
                    review_content = review_content.replace("## 🎯 今日概览", "## 🎯 今日概览" + distilled_section)
                else:
                    review_content = distilled_section + review_content

            # Step 2.7: 保留小时级时间轴在复盘正文
            if timeline and "## 🗓️ 时间轴" not in review_content:
                 review_content = review_content.replace("# 📅 每日复盘", f"# 📅 每日复盘\n\n## 🕒 今日时间轴 (Hourly Timeline)\n{timeline}")
            
            # Step 3: 【新增】批判性思考分析
            critical_analysis = ""
            if self.critical_thinker:
                try:
                    # 获取当日笔记路径
                    daily_note_path = self.vault_path / self.output_folder / f"{date_str}.md"
                    if daily_note_path.exists():
                        critical_analysis = self.critical_thinker.analyze_daily_thinking(str(daily_note_path))
                        # 追加到复盘内容
                        review_content += f"\n\n---\n\n{critical_analysis}\n"
                        print("✅ 批判性思考分析已添加")
                except Exception as e:
                    print(f"⚠️ 批判性思考分析失败: {e}")
            
            # Step 4: 【新增】元认知质量监控
            if self.metacognition and review_content:
                try:
                    # 监控本次复盘的质量
                    meta_analysis = self.metacognition.monitor_interaction(
                        ai_response=review_content,
                        user_question=f"为 {date_str} 生成每日复盘",
                        context=f"今日内容包含: {len(inputs['daily_note_content'])} 字符"
                    )
                    # 不追加到用户可见内容，仅记录到日志
                    print(f"✅ 元认知监控完成 - 质量分析已记录")
                except Exception as e:
                    print(f"⚠️ 元认知监控失败: {e}")
            
            # Step 2.8: 保留原始 Cognitive Stream (🧩)
            if inputs["daily_note_content"]:
                lines = inputs["daily_note_content"].split("\n")
                fragments = []
                in_fragment = False
                for line in lines:
                    if line.startswith("## 🧩"):
                        in_fragment = True
                        fragments.append(line)
                    elif line.startswith("## ") and not line.startswith("## 🧩"):
                        in_fragment = False
                    elif in_fragment:
                        fragments.append(line)
                
                if fragments:
                    review_content += "\n\n---\n\n# 🧩 原始流水记录 (Original Logs)\n\n" + "\n".join(fragments)

            # Step 3: 写入文件
            file_path = self.storage.create_note(
                title=date_str,
                content=review_content,
                folder=self.output_folder,
                overwrite=overwrite
            )
            
            # 统计信息
            stats = {
                "inbox_count": inputs["inbox_count"],
                "notes_count": inputs["notes_count"],
                "has_memory": bool(inputs["memory_content"] and "暂无" not in inputs["memory_content"]),
                "generated_at": datetime.now().isoformat()
            }
            
            return ReflectorResult(
                success=True,
                date=date_str,
                file_path=file_path,
                content=review_content,
                stats=stats
            )
        
        except Exception as e:
            return ReflectorResult(
                success=False,
                date=date_str,
                file_path=None,
                content="",
                stats={},
                error=f"生成复盘失败: {str(e)}"
            )
    
    async def agenerate_daily_review(
        self,
        date: Optional[datetime] = None,
        overwrite: bool = True
    ) -> ReflectorResult:
        """
        异步生成每日复盘报告
        """
        if date is None:
            date = datetime.now()
        
        date_str = date.strftime("%Y-%m-%d")
        
        try:
            # 收集数据
            inputs = self.scanner.get_daily_summary_inputs(date)
            
            # 异步调用 LLM
            from ..config.prompts import DAILY_REVIEW_PROMPT
            template = self._get_template("daily", DAILY_REVIEW_PROMPT)
            prompt = template.format(
                date=date_str,
                inbox_content=inputs["inbox_content"],
                notes_content=inputs["notes_content"],
                memory_content=inputs["memory_content"],
                daily_note_content=inputs["daily_note_content"]
            )
            review_content = await self.llm.agenerate(prompt)
            
            # 保留原始 Cognitive Stream (🧩)
            if inputs["daily_note_content"]:
                lines = inputs["daily_note_content"].split("\n")
                fragments = []
                in_fragment = False
                for line in lines:
                    if line.startswith("## 🧩"):
                        in_fragment = True
                        fragments.append(line)
                    elif line.startswith("## ") and not line.startswith("## 🧩"):
                        in_fragment = False
                    elif in_fragment:
                        fragments.append(line)
                
                if fragments:
                    review_content += "\n\n---\n\n# 🧩 原始流水记录 (Original Logs)\n\n" + "\n".join(fragments)
            
            # 写入文件
            file_path = self.storage.create_note(
                title=date_str,
                content=review_content,
                folder=self.output_folder,
                overwrite=overwrite
            )
            
            stats = {
                "inbox_count": inputs["inbox_count"],
                "notes_count": inputs["notes_count"],
                "has_memory": bool(inputs["memory_content"] and "暂无" not in inputs["memory_content"]),
                "generated_at": datetime.now().isoformat()
            }
            
            return ReflectorResult(
                success=True,
                date=date_str,
                file_path=file_path,
                content=review_content,
                stats=stats
            )
        
        except Exception as e:
            return ReflectorResult(
                success=False,
                date=date_str,
                file_path=None,
                content="",
                stats={},
                error=f"生成复盘失败: {str(e)}"
            )
    
    def _generate_review_with_llm(
        self,
        date: str,
        inbox_content: str,
        notes_content: str,
        memory_content: str,
        daily_note_content: str = ""
    ) -> str:
        """使用 LLM 生成复盘内容"""
        from ..config.prompts import DAILY_REVIEW_PROMPT
        template = self._get_template("daily", DAILY_REVIEW_PROMPT)
        
        # 优化：截断过长的每日笔记内容，避免超过 LLM 上下文限制
        processed_daily_content = self._trim_daily_content(daily_note_content)
        
        prompt = template.format(
            date=date,
            inbox_content=inbox_content,
            notes_content=notes_content,
            memory_content=memory_content,
            daily_note_content=processed_daily_content
        )
        return self.llm.generate(prompt)

    def _trim_daily_content(self, content: str, max_total_chars: int = 30000) -> str:
        """智能截断每日笔记中的日志内容"""
        if not content or len(content) <= max_total_chars:
            return content
            
        print(f"INFO: 每日笔记内容过长 ({len(content)} 字符)，正在进行智能截断...")
        
        # 将内容分割成片段（按 ## 🧩 分割）
        parts = []
        current_part = []
        
        lines = content.split("\n")
        for line in lines:
            if line.startswith("## 🧩"):
                if current_part:
                    parts.append("\n".join(current_part))
                current_part = [line]
            else:
                current_part.append(line)
        if current_part:
            parts.append("\n".join(current_part))
            
        if not parts:
            return content[:max_total_chars] + "\n\n...(内容过多，已截断)..."

        # 如果片段太多，计算每个片段的平均预算
        max_part_chars = max_total_chars // len(parts)
        if max_part_chars < 500:
            max_part_chars = 500 # 至少给每个记录留 500 字
            
        trimmed_parts = []
        for part in parts:
            if len(part) > max_part_chars:
                # 截断单个评价，保留头部和结尾（如果是 AI 记录，结尾也很重要）
                head = part[:int(max_part_chars * 0.7)]
                tail = part[-int(max_part_chars * 0.2):]
                trimmed_parts.append(f"{head}\n\n...[此处内容过长已截断]...\n\n{tail}")
            else:
                trimmed_parts.append(part)
        
        result = "\n\n".join(trimmed_parts)
        
        # 最终保险，如果还是太长则硬截断
        if len(result) > max_total_chars + 5000:
            return result[:max_total_chars] + "\n\n...(全局内容过多，已强制截断)..."
            
        return result

    def _distill_sops_from_tasks(self, tasks: List[FileInfo]) -> List[Dict[str, str]]:
        """从已完成的任务中蒸馏出可复用的 SOP (Playbooks)"""
        distilled_sops = []
        for task in tasks:
            # 仅处理状态为 'done' 且有实质执行记录的任务
            if "status: done" in task.content.lower() and len(task.content) > 1000:
                print(f"🚀 发现已完成的高价值任务: {task.title}，正在尝试提取 SOP...")
                
                prompt = f"""你是一个流程专家。分析以下任务执行记录，并提取出一份可复用的 SOP (Standard Operating Procedure)。
要求：
1. 提取核心操作步骤。
2. 识别使用的工具、命令或关键设置。
3. 以 'SOP - 任务名' 为标题。
4. 格式为标准的 Playbook Markdown。

任务执行记录：
{task.content}
"""
                sop_content = self.llm.generate(prompt, system_prompt="你擅长总结经验并将其转化为标准化的工作流程。")
                
                # 写入 playbooks 目录
                sop_title = f"SOP-{task.title}"
                file_path = self.storage.create_note(
                    title=sop_title,
                    content=sop_content,
                    folder="playbooks",
                    overwrite=False
                )
                
                if file_path:
                    distilled_sops.append({
                        "title": sop_title,
                        "path": str(file_path.relative_to(self.vault_path))
                    })
        return distilled_sops

    def generate_weekly_review(
        self,
        end_date: Optional[datetime] = None,
        overwrite: bool = True
    ) -> ReflectorResult:
        """
        生成每周复盘报告
        
        Args:
            end_date: 周结束日期（默认今天）
            overwrite: 是否覆盖
        
        Returns:
            ReflectorResult 对象
        """
        if end_date is None:
            end_date = datetime.now()
        
        # 计算本周范围
        start_date = end_date - timedelta(days=6)
        week_range = f"{start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}"
        filename = f"week_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
        
        try:
            # 收集本周每日复盘
            daily_summaries = self._collect_daily_summaries(start_date, end_date)
            
            # 收集本周笔记
            weekly_notes = self._collect_weekly_notes(start_date, end_date)
            
            # 获取长期记忆
            memory = self.scanner.get_memory_content()
            memory_content = self._format_memory(memory)
            
            # 生成周报
            from ..config.prompts import WEEKLY_REVIEW_PROMPT
            template = self._get_template("weekly", WEEKLY_REVIEW_PROMPT)
            prompt = template.format(
                week_range=week_range,
                daily_summaries=daily_summaries,
                weekly_notes=weekly_notes,
                memory_content=memory_content
            )
            review_content = self.llm.generate(prompt)
            
            # 写入文件
            file_path = self.storage.create_note(
                title=filename,
                content=review_content,
                folder="weekly",
                overwrite=overwrite
            )
            
            return ReflectorResult(
                success=True,
                date=week_range,
                file_path=file_path,
                content=review_content,
                stats={"type": "weekly", "days": 7}
            )
        
        except Exception as e:
            return ReflectorResult(
                success=False,
                date=week_range,
                file_path=None,
                content="",
                stats={},
                error=f"生成周报失败: {str(e)}"
            )
    
    def _collect_daily_summaries(self, start_date: datetime, end_date: datetime) -> str:
        """收集日期范围内的每日复盘"""
        summaries = []
        current = start_date
        
        while current <= end_date:
            date_str = current.strftime("%Y-%m-%d")
            daily_path = Path(self.vault_path) / "daily" / f"{date_str}.md"
            
            if daily_path.exists():
                try:
                    content = daily_path.read_text(encoding="utf-8")
                    # 截取核心内容
                    summaries.append(f"### {date_str}\n{content[:1500]}...\n")
                except Exception:
                    summaries.append(f"### {date_str}\n[读取失败]\n")
            else:
                summaries.append(f"### {date_str}\n[无复盘记录]\n")
            
            current += timedelta(days=1)
        
        return "\n".join(summaries) or "本周无每日复盘记录"
    
    def _collect_weekly_notes(self, start_date: datetime, end_date: datetime) -> str:
        """收集本周创建的笔记"""
        files = self.scanner.get_files_in_date_range("notes", start_date, end_date)
        
        if not files:
            return "本周无新增笔记"
        
        parts = [f"本周共创建/修改 {len(files)} 篇笔记：\n"]
        for f in files[:20]:  # 限制数量
            parts.append(f"- **{f.title}** ({f.modified.strftime('%m-%d')})")
        
        return "\n".join(parts)
    
    def _format_memory(self, memory: Dict[str, str]) -> str:
        """格式化长期记忆"""
        parts = []
        if memory.get("persona"):
            parts.append(f"**Persona:**\n{memory['persona'][:300]}")
        if memory.get("principles"):
            parts.append(f"**Principles:**\n{memory['principles'][:300]}")
        return "\n\n".join(parts) or "暂无长期记忆"
    
    def preview_daily_inputs(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        预览每日复盘的输入数据（不调用 LLM）
        
        用于调试或查看将要处理的内容
        
        Args:
            date: 目标日期
        
        Returns:
            输入数据字典
        """
        return self.scanner.get_daily_summary_inputs(date)
    
    def check_if_review_exists(self, date: Optional[datetime] = None) -> bool:
        """
        检查指定日期的复盘是否已存在
        
        Args:
            date: 目标日期
        
        Returns:
            是否存在
        """
        if date is None:
            date = datetime.now()
        
        date_str = date.strftime("%Y-%m-%d")
        review_path = Path(self.vault_path) / self.output_folder / f"{date_str}.md"
        return review_path.exists()


# 便捷函数
def generate_daily(vault_path: str, date: Optional[datetime] = None) -> ReflectorResult:
    """
    便捷函数：快速生成每日复盘
    
    Args:
        vault_path: Vault 路径
        date: 目标日期
    
    Returns:
        处理结果
    """
    reflector = Reflector(vault_path)
    return reflector.generate_daily_review(date)


def generate_weekly(vault_path: str, end_date: Optional[datetime] = None) -> ReflectorResult:
    """
    便捷函数：快速生成每周复盘
    
    Args:
        vault_path: Vault 路径
        end_date: 周结束日期
    
    Returns:
        处理结果
    """
    reflector = Reflector(vault_path)
    return reflector.generate_weekly_review(end_date)


