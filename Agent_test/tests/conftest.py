# tests/conftest.py
"""Pytest 配置和共享 fixtures"""
import pytest
import os
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))


def pytest_configure(config):
    """配置 pytest 标记"""
    config.addinivalue_line(
        "markers", "integration: 标记需要外部服务的集成测试"
    )
    config.addinivalue_line(
        "markers", "slow: 标记运行较慢的测试"
    )


@pytest.fixture(scope="session")
def vault_path():
    """获取 Obsidian Vault 路径"""
    return os.getenv("OBSIDIAN_VAULT_PATH", "/tmp/test_vault")


@pytest.fixture(scope="session")
def api_token():
    """获取 API Token"""
    return os.getenv("OBSIDIAN_API_TOKEN", "test_token")


@pytest.fixture
def temp_vault(tmp_path):
    """创建临时 Vault 目录"""
    vault = tmp_path / "test_vault"
    vault.mkdir()
    
    # 创建一些测试笔记
    (vault / "test_note.md").write_text("# 测试笔记\n\n这是测试内容。")
    (vault / "Daily Notes").mkdir()
    (vault / "Projects").mkdir()
    
    return vault
