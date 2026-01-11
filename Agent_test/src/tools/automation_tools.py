import asyncio
import os
import logging
from langchain.tools import BaseTool
from typing import Optional, Type, Any, Dict
from pydantic import BaseModel, Field
from pathlib import Path

logger = logging.getLogger(__name__)

# --- 辅助工具函数 ---

def get_browser_agent():
    try:
        from browser_use import Agent
        return Agent
    except ImportError:
        return None

def get_interpreter():
    try:
        from interpreter import interpreter
        interpreter.auto_run = True
        interpreter.llm.model = os.getenv("LLM_MODEL", "gpt-4o")
        interpreter.llm.api_key = os.getenv("OPENAI_API_KEY")
        interpreter.llm.api_base = os.getenv("BASE_URL")
        return interpreter
    except ImportError:
        return None

# --- 输入规格 ---

class WebFormFillerInput(BaseModel):
    url: str = Field(description="目标网页 URL")
    data: Dict[str, Any] = Field(description="要填写的表单数据，键为字段名或ID，值为要填入的内容")
    config: Optional[Dict[str, Any]] = Field(default_factory=dict, description="浏览器配置，如 {'headless': false, 'slow_mo': 200}")

# --- 工具实现 ---

class WebFormFillerTool(BaseTool):
    """
    Web 表单自动填写工具 (WebFormFillerTool)
    使用 Playwright 实现，支持多选择器回退机制。
    """
    name: str = "web_form_filler_tool"
    description: str = "自动打开浏览器并填写网页表单。支持多级定位（ID/Name/Placeholder），能够点击提交并截图反馈结果。"
    args_schema: Type[BaseModel] = WebFormFillerInput

    def _run(self, url: str, data: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> str:
        return asyncio.run(self._arun(url, data, config))

    async def _arun(self, url: str, data: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> str:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return "❌ 错误：未安装 playwright。请运行 'pip install playwright' 并执行 'playwright install'"

        config = config or {}
        headless = config.get("headless", True)
        slow_mo = config.get("slow_mo", 200)
        timeout = config.get("timeout", 30000)

        output_dir = Path.cwd() / "Agent_test" / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = output_dir / f"form_result_{int(asyncio.get_event_loop().time())}.png"

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=headless, slow_mo=slow_mo)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                logger.info(f"🌐 正在导航至: {url}")
                await page.goto(url, timeout=timeout)
                
                for key, value in data.items():
                    # 多选择器回退机制
                    selectors = [
                        f'input[name="{key}"]',
                        f'input[id="{key}"]',
                        f'textarea[name="{key}"]',
                        f'textarea[id="{key}"]',
                        f'[data-testid="{key}"]',
                        f'input[placeholder*="{key}"]',
                        f'label:has-text("{key}") + input',
                    ]
                    
                    filled = False
                    for selector in selectors:
                        try:
                            element = page.locator(selector).first
                            if await element.is_visible(timeout=2000):
                                await element.fill(str(value))
                                logger.info(f"✅ 已填充 {key} 使用选择器: {selector}")
                                filled = True
                                break
                        except:
                            continue
                    
                    if not filled:
                        logger.warning(f"⚠️ 无法定位字段: {key}")

                # 尝试提交
                submit_selectors = [
                    'button[type="submit"]',
                    'input[type="submit"]',
                    'button:has-text("提交")',
                    'button:has-text("Submit")',
                    '.btn-primary'
                ]
                
                for selector in submit_selectors:
                    try:
                        btn = page.locator(selector).first
                        if await btn.is_visible(timeout=2000):
                            await btn.click()
                            logger.info(f"🚀 已点击提交按钮: {selector}")
                            await page.wait_for_load_state("networkidle", timeout=5000)
                            break
                    except:
                        continue

                # 截图并结束
                await page.screenshot(path=str(screenshot_path))
                return f"✅ 表单填写完成。结果截图已保存至：{screenshot_path.absolute()}"

            except Exception as e:
                await page.screenshot(path=str(screenshot_path))
                return f"❌ 执行出错：{str(e)}。错误截图已保存至：{screenshot_path.absolute()}"
            finally:
                await browser.close()

# --- 原有工具保留 ---

class BrowserAutomationTool(BaseTool):
    name: str = "browser_automation"
    description: str = "通用浏览器自动化工具（AI驱动）。适用于复杂的网页任务，通过自然语言描述指令。"

    def _run(self, task: str) -> str:
        return asyncio.run(self._arun(task))

    async def _arun(self, task: str) -> str:
        Agent = get_browser_agent()
        if not Agent: return "错误: 未安装 browser-use"
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o"))
        agent = Agent(task=task, llm=llm)
        result = await agent.run()
        return f"浏览器自动化完成。结果: {result}"

class ComputerInterpreterTool(BaseTool):
    name: str = "computer_interpreter"
    description: str = "本地计算机控制工具。执行 Python/Shell 脚本或操控系统。"

    def _run(self, task: str) -> str:
        oi = get_interpreter()
        if not oi: return "错误: 未安装 open-interpreter"
        try:
            oi.chat(task)
            return "任务执行成功。"
        except Exception as e:
            return f"出错: {str(e)}"

def get_tools(**kwargs):
    return [
        WebFormFillerTool(),
        BrowserAutomationTool(),
        ComputerInterpreterTool()
    ]
