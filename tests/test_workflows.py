import pytest
from pathlib import Path
from datetime import datetime
from unittest.mock import MagicMock
from second_brain.workflows.archivist import Archivist
from second_brain.workflows.reflector import Reflector
from second_brain.config.settings import Settings

class MockLLM:
    def generate(self, prompt, system_prompt=None):
        if "Archivist" in prompt or "ROLE: The Archivist" in prompt.upper():
            return "---\ntitle: Test Note\ntags: [test]\n---\n# Test Note\n## TL;DR\nTest content"
        return "Daily Review Mock Content"

    async def agenerate(self, prompt, system_prompt=None):
        return self.generate(prompt, system_prompt)

@pytest.fixture
def mock_vault(tmp_path):
    # 创建模拟 Vault 结构
    (tmp_path / "inbox").mkdir()
    (tmp_path / "notes").mkdir()
    (tmp_path / "daily").mkdir()
    (tmp_path / "playbooks").mkdir()
    return tmp_path

def test_archivist_workflow(mock_vault):
    llm = MockLLM()
    archivist = Archivist(vault_path=str(mock_vault), llm_client=llm)
    
    result = archivist.process("Today I learned about RAG.")
    
    assert result.success is True
    assert (mock_vault / "notes" / "Test Note.md").exists()
    assert (mock_vault / "inbox").iterdir() is not None

def test_reflector_workflow(mock_vault):
    # 准备一些数据
    (mock_vault / "inbox" / "test.md").write_text("Some random thoughts", encoding="utf-8")
    
    llm = MockLLM()
    reflector = Reflector(vault_path=str(mock_vault), llm_client=llm)
    
    result = reflector.generate_daily_review()
    
    assert result.success is True
    date_str = datetime.now().strftime("%Y-%m-%d")
    assert (mock_vault / "daily" / f"{date_str}.md").exists()

def test_custom_template(mock_vault):
    # 创建自定义模板
    template_content = "Custom Template: {date}\nInbox: {inbox_content}"
    (mock_vault / "playbooks" / "daily_template.md").write_text(template_content, encoding="utf-8")
    
    llm = MagicMock()
    llm.generate.return_value = "Formatted with custom template"
    
    reflector = Reflector(vault_path=str(mock_vault), llm_client=llm)
    reflector.generate_daily_review()
    
    # 验证 format 是否被调用，包含我们的自定义标记
    args, kwargs = llm.generate.call_args
    assert "Custom Template" in args[0]
