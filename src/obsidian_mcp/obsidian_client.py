import requests
import json
from typing import List, Dict, Any, Optional
from pathlib import Path


class ObsidianClient:
    def __init__(self, vault_path: str, api_token: str, port: int = 27124):
        self.base_url = f"http://localhost:{port}"
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }
        self.vault_path = Path(vault_path)

    def list_notes(self) -> List[Dict[str, Any]]:
        """获取笔记列表"""
        try:
            response = requests.post(
                f"{self.base_url}/vault/",
                headers=self.headers,
                json={"path": ""}
            )
            response.raise_for_status()
            return response.json().get("files", [])
        except Exception as e:
            raise Exception(f"获取笔记列表失败: {str(e)}")

    def get_note_content(self, note_path: str) -> str:
        """读取笔记内容"""
        try:
            response = requests.post(
                f"{self.base_url}/file/",
                headers=self.headers,
                json={"path": note_path}
            )
            response.raise_for_status()
            return response.json().get("content", "")
        except Exception as e:
            raise Exception(f"读取笔记失败: {str(e)}")

    def create_note(self, path: str, content: str) -> bool:
        """创建新笔记"""
        try:
            response = requests.put(
                f"{self.base_url}/file/",
                headers=self.headers,
                json={"path": path, "content": content}
            )
            response.raise_for_status()
            return True
        except Exception as e:
            raise Exception(f"创建笔记失败: {str(e)}")

    def update_note(self, path: str, content: str) -> bool:
        """更新笔记内容"""
        try:
            response = requests.post(
                f"{self.base_url}/file/",
                headers=self.headers,
                json={"path": path, "content": content}
            )
            response.raise_for_status()
            return True
        except Exception as e:
            raise Exception(f"更新笔记失败: {str(e)}")

    def search_notes(self, query: str) -> List[Dict[str, Any]]:
        """搜索笔记"""
        try:
            response = requests.post(
                f"{self.base_url}/search/",
                headers=self.headers,
                json={"query": query}
            )
            response.raise_for_status()
            return response.json().get("results", [])
        except Exception as e:
            raise Exception(f"搜索笔记失败: {str(e)}")

    def get_daily_note(self, date_str: str = None) -> str:
        """获取或创建每日笔记（支持 Daily Notes 插件）"""
        if not date_str:
            from datetime import datetime
            date_str = datetime.now().strftime("%Y-%m-%d")

        path = f"Daily Notes/{date_str}.md"
        return self.get_note_content(path)

    def create_task(self, task: str, project: str = "Inbox") -> bool:
        """创建任务（支持 Tasks 插件格式）"""
        task_content = f"- [ ] {task}\n"
        inbox_path = f"{project}.md"

        try:
            # 尝试读取现有文件
            current_content = self.get_note_content(inbox_path)
            new_content = current_content + "\n" + task_content
        except:
            # 文件不存在，创建新文件
            new_content = f"# {project}\n\n{task_content}"

        return self.create_note(inbox_path, new_content)