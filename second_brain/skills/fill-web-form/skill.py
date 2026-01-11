# second_brain/skills/fill-web-form/skill.py
import logging
import asyncio
from typing import Dict, Optional

logger = logging.getLogger(__name__)

async def run(url: str, form_data: Dict[str, str], submit_selector: Optional[str] = None) -> str:
    """网页自动化填单逻辑 (Playwright 实现)"""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return "❌ 技能执行失败: 请先安装 playwright (pip install playwright && playwright install)"

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        try:
            logger.info(f"正在导航至: {url}")
            await page.goto(url, timeout=30000)
            
            for selector, value in form_data.items():
                logger.info(f"正在填充字段: {selector}")
                await page.fill(selector, value)
            
            if submit_selector:
                logger.info(f"点击提交按钮: {submit_selector}")
                await page.click(submit_selector)
                await page.wait_for_load_state("networkidle")
            
            screenshot_name = f"form_audit_{int(asyncio.get_event_loop().time())}.png"
            await page.screenshot(path=screenshot_name)
            
            await browser.close()
            return f"✅ 网页自动化任务执行成功！截图已保存为 {screenshot_name}"
            
        except Exception as e:
            await browser.close()
            return f"❌ 网页自动化执行失败: {str(e)}"
