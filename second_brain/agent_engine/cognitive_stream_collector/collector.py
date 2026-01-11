import json
import os
import logging
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
from ...storage.vault_scanner import VaultScanner

logger = logging.getLogger(__name__)

class DataCollector:
    """
    数据采集层：负责从多源提取原始碎片数据，包括去重机制。
    """
    _last_clipboard_content = "" # 简单的类级别缓存，用于去重
    _collected_hashes = set()  # 记录已采集内容的 hash
    _hashes_file = Path.home() / ".second_brain" / "collected_hashes.json"
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self._load_collected_hashes()
    
    def _load_collected_hashes(self):
        """从本地文件加载已采集内容的 hash"""
        try:
            DataCollector._hashes_file.parent.mkdir(parents=True, exist_ok=True)
            if DataCollector._hashes_file.exists():
                with open(DataCollector._hashes_file, 'r') as f:
                    DataCollector._collected_hashes = set(json.load(f))
                logger.info(f"📋 加载 {len(DataCollector._collected_hashes)} 条已采集记录")
        except Exception as e:
            logger.warning(f"⚠️  加载采集记录失败: {e}")
            DataCollector._collected_hashes = set()
    
    def _save_collected_hashes(self):
        """保存已采集内容的 hash"""
        try:
            with open(DataCollector._hashes_file, 'w') as f:
                json.dump(list(DataCollector._collected_hashes), f)
        except Exception as e:
            logger.warning(f"⚠️  保存采集记录失败: {e}")
    
    def _get_content_hash(self, content: str) -> str:
        """计算内容的 SHA256 hash，基于 URL + 最近内容的组合避免误判"""
        # 提取 URL（用于区分不同对话）
        url = ""
        for line in content.split('\n'):
            if line.startswith('URL:'):
                url = line.replace('URL:', '').strip()
                break
        
        # 提取核心对话内容（去掉标题、URL、引用标记）
        lines = content.split('\n')
        core_lines = [l for l in lines if not l.startswith('**') and not l.startswith('URL:') and not l.startswith('> 💡')]
        core_text = '\n'.join(core_lines)
        
        # 使用 URL + 最近 5000 字符作为 hash 依据（捕捉最新对话）
        # 这样即使同一个 URL，只要对话继续推进，hash 也会变化
        recent_content = core_text[-5000:] if len(core_text) > 5000 else core_text
        hash_base = f"{url}||{recent_content}"
        return hashlib.sha256(hash_base.encode()).hexdigest()
    
    def _is_duplicate(self, content: str) -> bool:
        """检查内容是否重复"""
        content_hash = self._get_content_hash(content)
        if content_hash in DataCollector._collected_hashes:
            return True
        return False
    
    def _mark_collected(self, content: str):
        """标记内容为已采集"""
        content_hash = self._get_content_hash(content)
        DataCollector._collected_hashes.add(content_hash)
        self._save_collected_hashes()

    def collect_from_chat(self, path: str) -> List[Dict[str, Any]]:
        """解析 ChatGPT 导出的 JSON 或文本文件"""
        p = Path(path)
        if not p.exists():
            return []
            
        results = []
        try:
            if p.suffix == '.json':
                with open(p, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for item in data:
                            # 兼容 ChatGPT 官方导出格式 (带有 mapping)
                            if "mapping" in item:
                                for node_id, node in item["mapping"].items():
                                    message = node.get("message")
                                    if message and message.get("content") and message["content"].get("parts"):
                                        parts = message["content"]["parts"]
                                        text = "\n".join([p for p in parts if isinstance(p, str)])
                                        if text:
                                            results.append({
                                                "source": "chatgpt",
                                                "datetime": datetime.fromtimestamp(message.get("create_time", datetime.now().timestamp())).isoformat(),
                                                "content": text
                                            })
                            # 兼容简单列表格式
                            else:
                                results.append({
                                    "source": "chat_json",
                                    "datetime": item.get("create_time", datetime.now().isoformat()),
                                    "content": item.get("text", "") or item.get("content", "")
                                })
            else:
                # 处理文本文件
                content = p.read_text(encoding='utf-8')
                results.append({
                    "source": "chat_file",
                    "datetime": datetime.now().isoformat(),
                    "content": content
                })
        except Exception as e:
            logger.error(f"解析 Chat 文件失败 {path}: {e}")
        return results

    def collect_from_terminal(self, history_path: str = None) -> List[Dict[str, Any]]:
        """解析 Shell 历史记录 (如 .zsh_history)"""
        path = history_path or os.path.expanduser("~/.zsh_history")
        if not os.path.exists(path):
            return []
            
        results = []
        try:
            # zsh history 格式通常是 : 1700000000:0;command
            with open(path, 'rb') as f:
                lines = f.readlines()[-50:] # 只取最后50条
                for line in lines:
                    try:
                        decoded = line.decode('utf-8', errors='ignore').strip()
                        if ';' in decoded:
                            meta, cmd = decoded.split(';', 1)
                            ts = meta.split(':')[1].strip()
                            results.append({
                                "source": "terminal",
                                "datetime": datetime.fromtimestamp(int(ts)).isoformat(),
                                "content": cmd
                            })
                    except:
                        continue
        except Exception as e:
            logger.error(f"解析 Terminal 历史失败: {e}")
        return results

    def _build_applescript(self, app_name: str, domains: List[str]) -> str:
        """构建通用的浏览器抓取 AppleScript，优先返回当前活跃标签页"""
        domain_list = "{" + ", ".join([f'"{d}"' for d in domains]) + "}"
        # Safari 的 tab 名称字段是 name，其余浏览器是 title
        title_expr = "name of theTab" if app_name == "Safari" else "title of theTab"
        js_expr = "do JavaScript" if app_name == "Safari" else "execute javascript"
        
        # 不同浏览器获取活跃标签页的方式
        if app_name == "Safari":
            active_tab_script = "index of current tab of theWindow"
        else:
            active_tab_script = "active tab index of theWindow"
        
        return f'''
            tell application "{app_name}"
                try
                    set matchedTabs to {{}}
                    set frontWinIndex to 0
                    try
                        set frontWindow to front window
                        repeat with winIndex from 1 to (count windows)
                            if window winIndex is frontWindow then
                                set frontWinIndex to winIndex
                                exit repeat
                            end if
                        end repeat
                    end try
                    
                    repeat with winIndex from 1 to (count windows)
                        set theWindow to window winIndex
                        set isFrontWindow to (winIndex = frontWinIndex)
                        set activeTabIdx to 0
                        if isFrontWindow then
                            try
                                set activeTabIdx to {active_tab_script}
                            end try
                        end if
                        
                        repeat with tabIndex from 1 to (count tabs of theWindow)
                            set theTab to tab tabIndex of theWindow
                            set theURL to URL of theTab
                            set theTitle to {title_expr}
                            if theURL is not missing value and theTitle is not missing value then
                                set isMatch to false
                                repeat with d in {domain_list}
                                    if theURL contains (contents of d) then
                                        set isMatch to true
                                    end if
                                end repeat
                                if isMatch then
                                    try
                                        set theContent to ({js_expr} "document.body.innerText" in theTab)
                                    on error
                                        set theContent to ""
                                    end try
                                    if theContent is not "" then
                                        set isActive to (isFrontWindow and tabIndex = activeTabIdx)
                                        set tabInfo to theURL & "|||" & theTitle & "|||" & theContent & "|||" & isActive
                                        set end of matchedTabs to {{info: tabInfo, isActive: isActive, Length: (length of theContent)}}
                                    end if
                                end if
                            end if
                        end repeat
                    end repeat
                    
                    -- 优先返回活跃标签页，其次返回内容最长的
                    if (count of matchedTabs) > 0 then
                        set selectedTab to ""
                        repeat with aTab in matchedTabs
                            if (isActive of aTab) is true then
                                set selectedTab to (info of aTab)
                                exit repeat
                            end if
                        end repeat
                        
                        if selectedTab is "" then
                            set maxLen to 0
                            repeat with aTab in matchedTabs
                                if (Length of aTab) > maxLen then
                                    set maxLen to (Length of aTab)
                                    set selectedTab to (info of aTab)
                                end if
                            end repeat
                        end if
                        return selectedTab
                    else
                        return ""
                    end if
                end try
            end tell
        '''

    def collect_from_browser(self) -> List[Dict[str, Any]]:
        """利用 AppleScript 获取浏览器标签页内容 (macOS)
        改进点：
        - 深度 / 其他 AI 域名分两轮抓取，避免只抓 DeepSeek
        - 每轮只取该域名组中内容最长的标签
        - 运行内去重 + 全局 hash 去重，避免重复记录
        """
        import subprocess
        results: List[Dict[str, Any]] = []
        local_hashes = set()  # 本次调用内的去重，防止同一次采集重复

        browsers = ["Google Chrome", "Arc", "Safari"]
        domain_groups = [
            ["deepseek"],
            ["chatgpt", "claude", "perplexity", "eqing"]  # 包含 EasyChat
        ]

        for browser in browsers:
            # Safari 总是可用，其他浏览器需要判断是否运行
            try:
                check_proc = subprocess.run(['pgrep', '-x', browser], capture_output=True)
                if check_proc.returncode != 0 and browser != "Safari":
                    logger.debug(f"浏览器 {browser} 未运行")
                    continue
            except Exception:
                pass

            for domains in domain_groups:
                script = self._build_applescript(browser, domains)
                try:
                    logger.info(f"🌐 正在从 {browser} 采集域名 {domains} ...")
                    proc = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=8)
                    if proc.returncode != 0:
                        logger.warning(f"❌ {browser} AppleScript 执行失败: {proc.stderr}")
                        continue

                    output = proc.stdout.strip()
                    if not output:
                        continue

                    if "|||" not in output:
                        logger.warning(f"❌ {browser} 输出格式无效，缺少分隔符 |||")
                        continue

                    parts = output.split("|||")
                    if len(parts) < 2:
                        continue

                    url = parts[0].strip()
                    title = parts[1].strip()
                    body_content = parts[2].strip() if len(parts) > 2 else ""
                    is_active = parts[3].strip() == "true" if len(parts) > 3 else False

                    logger.info(f"   → URL: {url[:80]} | Title: {title[:60]} | Len: {len(body_content)} | Active: {is_active}")

                    final_content = f"**{title}**\nURL: {url}"
                    if body_content and len(body_content) > 100:
                        # 智能截取：对于长对话，保留最后 10000 字符（包含最新内容）
                        # 同时如果内容很长（>20000），也保留开头 2000 字符（对话上下文）
                        if len(body_content) > 20000:
                            context_part = body_content[:2000]
                            recent_part = body_content[-10000:]
                            important_part = context_part + "\n\n... [中间内容已省略] ...\n\n" + recent_part
                        else:
                            important_part = body_content[-10000:]
                        final_content += f"\n\n> 💡 **AI 对话快照 {'(当前活跃标签页)' if is_active else '(最长内容标签页)'}**:\n\n{important_part}"
                    else:
                        logger.warning(f"  ⚠️  JavaScript 提取失败或内容为空，仅保存 URL 和标题")

                    # 本次调用内去重
                    local_hash = self._get_content_hash(final_content)
                    if local_hash in local_hashes:
                        logger.info("  ⏭️  本轮采集中检测到重复，跳过")
                        continue

                    # 全局去重
                    if self._is_duplicate(final_content):
                        logger.info("  ⏭️  全局去重命中，跳过")
                        continue

                    self._mark_collected(final_content)
                    local_hashes.add(local_hash)
                    logger.info(f"  ✓ 已提取 {len(body_content)} 字符内容（✅ 新内容）")

                    results.append({
                        "source": "browser",
                        "datetime": datetime.now().isoformat(),
                        "content": final_content
                    })

                except subprocess.TimeoutExpired:
                    logger.warning(f"⏱️  {browser} AppleScript 超时 (8秒)")
                except Exception as e:
                    logger.error(f"❌ {browser} 采集异常: {e}", exc_info=True)

        logger.info(f"🎉 浏览器采集完成: 共获得 {len(results)} 个对话片段")
        return results

    def collect_from_downloads(self) -> List[Dict[str, Any]]:
        """自动发现 Downloads 文件夹中的 AI 导出文件 (最近 1 小时内)"""
        downloads = Path.home() / "Downloads"
        if not downloads.exists():
            return []
            
        patterns = ["chatgpt-*.json", "DeepSeek_Chat_*.md", "claude_*.json", "*.txt"]
        results = []
        
        for pattern in patterns:
            try:
                for file in downloads.glob(pattern):
                    mtime = os.path.getmtime(file)
                    # 只处理最近 1 小时内的文件，避免全量扫描太重
                    if (datetime.now().timestamp() - mtime) < 3600:
                        # 对于 txt，检查内容是否有 AI 特征
                        if file.suffix == '.txt':
                            content_preview = file.read_text(errors='ignore')[:500]
                            if "DeepSeek" not in content_preview and "ChatGPT" not in content_preview:
                                continue
                                
                        results.extend(self.collect_from_chat(str(file)))
            except Exception as e:
                logger.error(f"扫描 Downloads 失败: {e}")
        return results

    def collect_from_clipboard(self) -> List[Dict[str, Any]]:
        """获取剪贴板内容 (仅当内容看起来像 AI 对话或高价值文本时，并去重)"""
        import subprocess
        try:
            proc = subprocess.run(['pbpaste'], capture_output=True, text=True, timeout=2)
            if proc.returncode == 0:
                content = proc.stdout.strip()
                
                # 长度检查
                if len(content) < 50:
                    return []
                
                # 过滤掉日志类/错误消息类内容（这些通常不是有价值的知识）
                skip_patterns = [
                    "正在启动智能精炼",
                    "Request failed",
                    "status code 404",
                    "异常:",
                    "❌",
                    "[ERROR]",
                    "Traceback",
                    "Error:",
                ]
                if any(pattern in content for pattern in skip_patterns):
                    logger.debug("📋 剪贴板内容看起来像日志/错误信息，跳过")
                    return []
                
                # 使用 hash 去重
                if self._is_duplicate(content):
                    logger.debug("📋 剪贴板内容重复，跳过")
                    return []
                
                # 标记为已采集
                self._mark_collected(content)
                
                return [{
                    "source": "clipboard",
                    "datetime": datetime.now().isoformat(),
                    "content": content
                }]
        except:
            pass
        return []

    def collect_from_vault(self, vault_path: str) -> List[Dict[str, Any]]:
        """利用 VaultScanner 扫描笔记改动"""
        scanner = VaultScanner(vault_path)
        changed_notes = scanner.get_today_changed_notes()
        results = []
        for note in changed_notes:
            results.append({
                "source": "vault",
                "datetime": note.modified.isoformat(),
                "content": f"修改笔记: {note.title}\n路径: {note.path.relative_to(vault_path)}"
            })
        return results

    def collect_active_activity(self) -> Dict[str, Any]:
        """获取当前屏幕活动信息 (前台程序和窗口标题)"""
        import subprocess
        script = '''
            global frontApp, windowTitle
            set windowTitle to ""
            tell application "System Events"
                set frontApp to name of first application process whose frontmost is true
                try
                    tell process frontApp
                        set windowTitle to name of window 1
                    end tell
                end try
            end tell
            return frontApp & "|" & windowTitle
        '''
        try:
            cmd = ['osascript', '-e', script]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
            if proc.returncode == 0:
                parts = proc.stdout.strip().split('|')
                app = parts[0]
                title = parts[1] if len(parts) > 1 else ""
                return {
                    "app": app,
                    "title": title,
                    "datetime": datetime.now().isoformat()
                }
        except Exception as e:
            logger.error(f"Failed to collect activity: {e}")
        return {"app": "Unknown", "title": "", "datetime": datetime.now().isoformat()}

    def capture_screenshot(self, save_dir: str = None, analyze: bool = True) -> Dict[str, Any]:
        """
        截取屏幕并可选地进行 AI 分析
        
        Args:
            save_dir: 截图保存目录，默认为 ~/.second_brain/screenshots/
            analyze: 是否使用 AI 分析截图内容
            
        Returns:
            包含截图路径和分析结果的字典
        """
        import subprocess
        import base64
        
        # 设置保存目录
        if save_dir is None:
            save_dir = Path.home() / ".second_brain" / "screenshots"
        else:
            save_dir = Path(save_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_path = save_dir / f"screen_{timestamp}.png"
        
        try:
            # 使用 macOS screencapture 命令截图
            # -x: 不播放快门声音
            # -C: 包含光标
            cmd = ['screencapture', '-x', '-C', str(screenshot_path)]
            proc = subprocess.run(cmd, capture_output=True, timeout=5)
            
            if proc.returncode != 0:
                logger.error(f"❌ 截图失败: {proc.stderr}")
                return {"success": False, "error": "截图命令执行失败"}
            
            if not screenshot_path.exists():
                logger.error("❌ 截图文件未生成")
                return {"success": False, "error": "截图文件未生成"}
            
            logger.info(f"📸 截图已保存: {screenshot_path}")
            
            result = {
                "success": True,
                "path": str(screenshot_path),
                "timestamp": timestamp,
                "datetime": datetime.now().isoformat()
            }
            
            # AI 分析截图
            if analyze:
                analysis = self._analyze_screenshot(screenshot_path)
                result["analysis"] = analysis
                logger.info(f"🔍 截图分析完成: {analysis[:100]}...")
            
            return result
            
        except subprocess.TimeoutExpired:
            logger.error("❌ 截图超时")
            return {"success": False, "error": "截图超时"}
        except Exception as e:
            logger.error(f"❌ 截图异常: {e}")
            return {"success": False, "error": str(e)}
    
    def _analyze_screenshot(self, image_path: Path) -> str:
        """使用视觉模型分析截图内容"""
        import base64
        from PIL import Image
        import io
        
        try:
            # 读取并压缩图片（降低分辨率以加快处理速度）
            img = Image.open(image_path)
            original_size = img.size
            
            # 如果图片宽度超过1920，等比例缩小
            max_width = 1920
            if img.width > max_width:
                ratio = max_width / img.width
                new_size = (max_width, int(img.height * ratio))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
                logger.info(f"📐 图片已压缩: {original_size} -> {new_size}")
            
            # 转为JPEG格式以减小体积（质量85%）
            buffer = io.BytesIO()
            img.convert('RGB').save(buffer, format='JPEG', quality=85, optimize=True)
            image_data = base64.b64encode(buffer.getvalue()).decode("utf-8")
            
            # 尝试使用本地视觉模型 (如 LM Studio 的多模态模型)
            import httpx
            
            # 构建视觉分析请求
            prompt = """请简洁描述这张屏幕截图中的内容，重点关注：
1. 用户正在使用什么应用程序
2. 正在进行什么任务或工作
3. 屏幕上有什么重要的信息或内容

请用一段话概括，不超过100字。"""
            
            logger.info("🤖 开始调用视觉模型分析截图...")
            
            # 首先尝试视觉模型
            try:
                response = httpx.post(
                    "http://localhost:1234/v1/chat/completions",
                    json={
                        "model": "qwen/qwen3-vl-8b",  # 使用 Qwen3-VL 视觉模型
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {
                                        "type": "image_url",
                                        "image_url": {
                                            "url": f"data:image/png;base64,{image_data}"
                                        }
                                    }
                                ]
                            }
                        ],
                        "max_tokens": 200,
                        "stream": False
                    },
                    timeout=httpx.Timeout(120.0, connect=5.0)  # 总超时120秒（视觉模型较慢），连接超时5秒
                )
                
                logger.info("✅ 视觉模型响应成功")
                
                if response.status_code == 200:
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
            except httpx.ConnectTimeout:
                logger.warning("⚠️ 视觉模型连接超时（服务未启动或端口错误）")
                return "（视觉模型未运行，截图已保存）"
            except httpx.ReadTimeout:
                logger.warning("⚠️ 视觉模型分析超时（可能图片过大或模型响应慢）")
                return "（视觉分析超时，截图已保存）"
            except httpx.ConnectError as ce:
                logger.warning(f"⚠️ 无法连接到视觉模型: {ce}")
                return "（视觉模型未运行，截图已保存）"
            except Exception as ve:
                logger.warning(f"⚠️ 视觉模型处理失败: {ve}")
                return f"（截图已保存: {image_path.name}）"
                
        except Exception as e:
            logger.warning(f"⚠️ 截图分析失败: {e}")
            return f"（截图已保存: {image_path.name}）"
            logger.warning(f"⚠️ 截图分析失败: {e}")
            return f"（分析失败，截图已保存: {image_path.name}）"
    
    def cleanup_old_screenshots(self, max_age_hours: int = 24, max_count: int = 100):
        """清理旧截图，避免占用过多空间"""
        save_dir = Path.home() / ".second_brain" / "screenshots"
        if not save_dir.exists():
            return
        
        screenshots = sorted(save_dir.glob("screen_*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
        
        now = datetime.now().timestamp()
        deleted = 0
        
        for i, screenshot in enumerate(screenshots):
            age_hours = (now - screenshot.stat().st_mtime) / 3600
            
            # 删除超过 max_age_hours 的或超过 max_count 数量的
            if age_hours > max_age_hours or i >= max_count:
                screenshot.unlink()
                deleted += 1
        
        if deleted > 0:
            logger.info(f"🧹 已清理 {deleted} 张旧截图")
