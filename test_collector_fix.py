#!/usr/bin/env python3
"""独立测试脚本：测试修复后的浏览器采集功能"""
import sys
import os
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

# 直接导入必要的模块，避免循环依赖
sys.path.insert(0, os.path.dirname(__file__))

# 导入必要的类
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

# 复制 DataCollector 的核心逻辑进行测试
class TestDataCollector:
    """测试用的数据采集器"""
    _collected_hashes = set()
    _hashes_file = Path.home() / ".second_brain" / "collected_hashes.json"
    
    def __init__(self):
        self._load_collected_hashes()
    
    def _load_collected_hashes(self):
        try:
            self._hashes_file.parent.mkdir(parents=True, exist_ok=True)
            if self._hashes_file.exists():
                with open(self._hashes_file, 'r') as f:
                    self._collected_hashes = set(json.load(f))
                logger.info(f"📋 加载 {len(self._collected_hashes)} 条已采集记录")
        except Exception as e:
            logger.warning(f"⚠️  加载采集记录失败: {e}")
            self._collected_hashes = set()
    
    def _get_content_hash(self, content: str) -> str:
        url = ""
        for line in content.split('\n'):
            if line.startswith('URL:'):
                url = line.replace('URL:', '').strip()
                break
        
        lines = content.split('\n')
        core_lines = [l for l in lines if not l.startswith('**') and not l.startswith('URL:') and not l.startswith('> 💡')]
        core_text = '\n'.join(core_lines)
        
        recent_content = core_text[-5000:] if len(core_text) > 5000 else core_text
        hash_base = f"{url}||{recent_content}"
        return hashlib.sha256(hash_base.encode()).hexdigest()
    
    def _is_duplicate(self, content: str) -> bool:
        content_hash = self._get_content_hash(content)
        return content_hash in self._collected_hashes
    
    def _mark_collected(self, content: str):
        content_hash = self._get_content_hash(content)
        self._collected_hashes.add(content_hash)
    
    def _build_applescript(self, app_name: str, domains: List[str]) -> str:
        """构建AppleScript，优先返回当前活跃标签页"""
        domain_list = "{" + ", ".join([f'"{d}"' for d in domains]) + "}"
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
        import subprocess
        results = []
        local_hashes = set()
        
        browsers = ["Google Chrome", "Arc", "Safari"]
        domain_groups = [
            ["deepseek"],
            ["chatgpt", "claude", "perplexity", "eqing"]
        ]
        
        for browser in browsers:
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
                        logger.warning(f"❌ {browser} 执行失败: {proc.stderr}")
                        continue
                    
                    output = proc.stdout.strip()
                    if not output or "|||" not in output:
                        continue
                    
                    parts = output.split("|||")
                    if len(parts) < 2:
                        continue
                    
                    url = parts[0].strip()
                    title = parts[1].strip()
                    body_content = parts[2].strip() if len(parts) > 2 else ""
                    is_active = parts[3].strip() == "true" if len(parts) > 3 else False
                    
                    logger.info(f"   → URL: {url[:80]}")
                    logger.info(f"   → Title: {title[:60]}")
                    logger.info(f"   → 内容长度: {len(body_content)} 字符")
                    logger.info(f"   → 活跃状态: {'✅ 当前活跃标签页' if is_active else '⏸️  后台标签页'}")
                    
                    final_content = f"**{title}**\nURL: {url}"
                    if body_content and len(body_content) > 100:
                        if len(body_content) > 20000:
                            context_part = body_content[:2000]
                            recent_part = body_content[-10000:]
                            important_part = context_part + "\n\n... [中间内容已省略] ...\n\n" + recent_part
                        else:
                            important_part = body_content[-10000:]
                        final_content += f"\n\n> 💡 **AI 对话快照 {'(当前活跃标签页)' if is_active else '(最长内容标签页)'}**:\n\n{important_part}"
                    
                    local_hash = self._get_content_hash(final_content)
                    if local_hash in local_hashes:
                        logger.info("  ⏭️  本轮采集中检测到重复，跳过")
                        continue
                    
                    if self._is_duplicate(final_content):
                        logger.info("  ⏭️  全局去重命中，跳过")
                        continue
                    
                    self._mark_collected(final_content)
                    local_hashes.add(local_hash)
                    logger.info(f"  ✅ 新内容已记录")
                    
                    results.append({
                        "source": "browser",
                        "datetime": datetime.now().isoformat(),
                        "content": final_content,
                        "is_active": is_active
                    })
                
                except subprocess.TimeoutExpired:
                    logger.warning(f"⏱️  {browser} AppleScript 超时")
                except Exception as e:
                    logger.error(f"❌ {browser} 采集异常: {e}")
        
        logger.info(f"\n🎉 浏览器采集完成: 共获得 {len(results)} 个对话片段")
        return results


if __name__ == "__main__":
    print("=" * 80)
    print("测试修复后的浏览器采集功能")
    print("=" * 80)
    print()
    
    collector = TestDataCollector()
    results = collector.collect_from_browser()
    
    print("\n" + "=" * 80)
    print(f"📊 采集结果汇总")
    print("=" * 80)
    print(f"\n共采集到 {len(results)} 个对话片段:\n")
    
    for i, r in enumerate(results, 1):
        lines = r['content'].split('\n')
        title = lines[0] if lines else 'Unknown'
        is_active = r.get('is_active', False)
        status = "✅ 当前活跃标签页" if is_active else "⏸️  后台标签页"
        
        print(f"{i}. {title}")
        print(f"   状态: {status}")
        print(f"   长度: {len(r['content'])} 字符")
        print()
