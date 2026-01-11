import os
import asyncio
from typing import List, Any, Tuple, Optional, Dict, Set
from datetime import datetime
import json
import traceback
from pathlib import Path
import re
from collections import defaultdict
import numpy as np
import faiss
from faiss import read_index
from sentence_transformers import SentenceTransformer

# LangChain 相关导入
from langchain.agents import initialize_agent
from langchain.tools import BaseTool
from pydantic import Field

try:
    from langchain_core.messages import SystemMessage
except Exception:
    try:
        from langchain.schema import SystemMessage as SystemMessageSchema

        SystemMessage = lambda content: SystemMessageSchema(content=content)
    except Exception:
        class SystemMessage:
            def __init__(self, content: str):
                self.content = content

from dotenv import load_dotenv

load_dotenv()

try:
    from langchain.memory.buffer import ConversationBufferMemory
except Exception:
    try:
        from langchain.memory import ConversationBufferMemory
    except Exception:
        ConversationBufferMemory = None


# ===== 修复 DuckDuckGo 搜索导入 ===== #
def get_search_tool():
    """安全地获取搜索工具，兼容不同版本"""
    try:
        # 尝试新版导入
        from langchain_community.tools import DuckDuckGoSearchRun
        return DuckDuckGoSearchRun()
    except ImportError:
        try:
            # 尝试旧版导入
            from langchain_community.tools.ddg_search.tool import DuckDuckGoSearchRun
            return DuckDuckGoSearchRun()
        except ImportError:
            try:
                # 尝试最基础的导入
                from langchain_community.utilities import DuckDuckGoSearchAPIWrapper
                from langchain_community.tools import Tool
                search = DuckDuckGoSearchAPIWrapper()
                return Tool(
                    name="duckduckgo_search",
                    description="Search the web for current information",
                    func=search.run
                )
            except ImportError:
                print("WARNING: DuckDuckGo搜索工具不可用，将使用模拟搜索工具")

                # 创建一个模拟搜索工具
                class MockSearchTool(BaseTool):
                    name: str = "duckduckgo_search"
                    description: str = "搜索网络获取最新信息（当前不可用）"

                    def _run(self, query: str) -> str:
                        return f"🔍 搜索功能当前不可用。搜索词: '{query}'\n请安装 duckduckgo-search 包: pip install duckduckgo-search"

                return MockSearchTool()


# ===== Embedding 查询后端 ===== #
class EmbeddingBackend:
    def __init__(self, model: str):
        self.model = model

    def embed(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError


class STBackend(EmbeddingBackend):
    def __init__(self, model: str = 'sentence-transformers/all-MiniLM-L6-v2'):
        super().__init__(model)
        os.environ.setdefault("HF_HUB_DISABLE_HEAD_REQUESTS", "1")
        os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

        print(f"DEBUG: HF_HUB_DISABLE_HEAD_REQUESTS = {os.environ.get('HF_HUB_DISABLE_HEAD_REQUESTS')}")
        print(f"DEBUG: HF_ENDPOINT = {os.environ.get('HF_ENDPOINT')}")

        local_dir = os.environ.get("HF_LOCAL_MODEL_DIR")
        local_only = os.environ.get("HF_LOCAL_ONLY", "0") == "1"
        try:
            if local_dir and Path(local_dir).exists():
                print(f"INFO: 尝试从本地目录加载 SentenceTransformer 模型: {local_dir}")
                self.model_obj = SentenceTransformer(local_dir, cache_folder=local_dir)
            else:
                print(
                    f"INFO: 尝试从 Hugging Face 加载 SentenceTransformer 模型: {model} (local_files_only={local_only})")
                self.model_obj = SentenceTransformer(
                    model,
                    cache_folder=os.environ.get("HF_CACHE_DIR", None),
                    local_files_only=local_only
                )
        except Exception as e:
            error_msg = (
                f"加载 SentenceTransformer 模型 '{model}' 失败。请检查网络连接、Hugging Face 镜像设置或模型路径。\n"
                "可能的解决方案：\n"
                "1) 确保网络畅通，或设置代理；\n"
                "2) 设置环境变量 HF_HUB_DISABLE_HEAD_REQUESTS=1 禁用 HEAD 请求；\n"
                "3) 设置环境变量 HF_ENDPOINT=https://hf-mirror.com 使用 Hugging Face 镜像；\n"
                "4) 预先手动下载模型到本地。\n"
                f"底层错误信息：{e}"
            )
            raise RuntimeError(error_msg)

    def embed(self, texts: List[str]) -> List[List[float]]:
        embs = self.model_obj.encode(texts, batch_size=64, show_progress_bar=False, normalize_embeddings=True)
        return [e.tolist() for e in embs]


class OpenAIBackend(EmbeddingBackend):
    def __init__(self, model: str = 'text-embedding-3-small', api_key: Optional[str] = None,
                 base_url: Optional[str] = None):
        super().__init__(model)
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.base_url = base_url or os.getenv('OPENAI_BASE_URL') or os.getenv('BASE_URL')
        if not self.api_key:
            raise RuntimeError('OPENAI_API_KEY not set for openai backend')
        try:
            from openai import OpenAI as _OpenAI
            self.client = _OpenAI(api_key=self.api_key, base_url=self.base_url)
            self.use_new = True
        except Exception:
            import openai
            openai.api_key = self.api_key
            if self.base_url:
                openai.base_url = self.base_url
            self.client = openai
            self.use_new = False

    def embed(self, texts: List[str]) -> List[List[float]]:
        if self.use_new:
            out = []
            B = 128
            for i in range(0, len(texts), B):
                batch = texts[i:i + B]
                resp = self.client.embeddings.create(model=self.model, input=batch)
                out.extend([d.embedding for d in resp.data])
            return out
        else:
            import openai
            out = []
            B = 128
            for i in range(0, len(texts), B):
                batch = texts[i:i + B]
                resp = openai.Embedding.create(model=self.model, input=batch)
                out.extend([d['embedding'] for d in resp['data']])
            return out


class OllamaBackend(EmbeddingBackend):
    def __init__(self, model: str = 'nomic-embed-text', host: str = 'http://localhost:11434'):
        super().__init__(model)
        import requests
        self.host = host.rstrip('/')

    def embed(self, texts: List[str]) -> List[List[float]]:
        import requests
        url = f"{self.host}/api/embeddings"
        out: List[List[float]] = []
        for t in texts:
            resp = requests.post(url, json={"model": self.model, "prompt": t})
            resp.raise_for_status()
            out.append(resp.json()["embedding"])
        return out


# ===== Faiss 检索器 ===== #
class FaissSearcher:
    def __init__(self, index_dir: str, embed_backend: EmbeddingBackend):
        self.index_dir = Path(index_dir)

        if not self.index_dir.exists():
            raise FileNotFoundError(f"FAISS 索引目录不存在: '{self.index_dir}'。请先运行 build_faiss_index.py 生成索引。")
        if not (self.index_dir / 'meta.json').exists():
            raise FileNotFoundError(f"FAISS 元数据文件 'meta.json' 不存在于 '{self.index_dir}'。")
        if not (self.index_dir / 'index.faiss').exists():
            raise FileNotFoundError(f"FAISS 索引文件 'index.faiss' 不存在于 '{self.index_dir}'。")

        self.meta = json.loads((self.index_dir / 'meta.json').read_text(encoding='utf-8'))
        self.items = self.meta['items']
        self.dim = self.meta['dim']
        self.count = self.meta['count']

        if self.count == 0:
            print(f"WARNING: FAISS 索引 '{self.index_dir}' 中没有包含任何向量 (count=0)。语义检索将无法工作。")

        self.index = read_index(str(self.index_dir / 'index.faiss'))
        self.backend = embed_backend

    def search(self, text: str, k: int = 8) -> List[Dict[str, Any]]:
        if self.count == 0:
            print("WARNING: FAISS 索引为空，无法执行搜索。")
            return []

        vec = np.array(self.backend.embed([text])[0], dtype='float32')
        faiss.normalize_L2(vec.reshape(1, -1))
        D, I = self.index.search(vec.reshape(1, -1), min(k, self.count))
        hits = []
        for score, idx in zip(D[0], I[0]):
            if int(idx) < 0:
                continue
            item = dict(self.items[int(idx)])
            item['score'] = float(score)
            hits.append(item)
        return hits


# ===== Obsidian 索引器 ===== #
class ObsidianVaultIndexer:
    def __init__(self, vault_path: Optional[str], faiss_dir: Optional[str] = None,
                 backend: str = 'st', model: Optional[str] = None):
        self.vault_path = Path(vault_path) if vault_path else None
        self.notes: List[Dict] = []
        self.link_graph: Dict[str, Set[str]] = defaultdict(set)
        self.is_indexed = False

        if backend == 'st':
            self.embedder = STBackend(model or 'sentence-transformers/all-MiniLM-L6-v2')
        elif backend == 'openai':
            self.embedder = OpenAIBackend(model or 'text-embedding-3-small')
        elif backend == 'ollama':
            self.embedder = OllamaBackend(model or 'nomic-embed-text')
        else:
            raise ValueError(f"Unknown backend: {backend}")

        self.searcher: Optional[FaissSearcher] = None
        if faiss_dir:
            try:
                self.searcher = FaissSearcher(faiss_dir, self.embedder)
                print(f"INFO: FAISS 索引 '{faiss_dir}' 加载成功。")
            except FileNotFoundError as e:
                print(f"WARNING: FAISS 索引加载失败：{e}。语义检索功能将不可用。")
                self.searcher = None
            except Exception as e:
                print(f"ERROR: 加载 FAISS 索引时发生未知错误：{e}。语义检索功能将不可用。")
                traceback.print_exc()
                self.searcher = None

    def index_vault(self) -> Dict[str, Any]:
        if not self.vault_path or not self.vault_path.exists():
            print(
                f"WARNING: Obsidian Vault 路径 '{self.vault_path}' 不存在或未提供。将只使用 FAISS 索引进行检索（如果已加载）。")
            self.is_indexed = True
            return {"total_notes": 0, "total_links": 0, "indexed_time": datetime.now().isoformat()}

        md_files = list(self.vault_path.rglob('*.md'))
        for md in md_files:
            try:
                content = md.read_text(encoding='utf-8', errors='ignore')
            except Exception as e:
                print(f"WARNING: 读取文件 '{md}' 失败: {e}。跳过此文件。")
                content = ''
            title = md.stem
            links = self._extract_links(content)
            self.notes.append({
                'path': str(md),
                'title': title,
                'folder': str(md.parent.relative_to(self.vault_path)),
                'explicit_links': links,
            })
            for lk in links:
                self.link_graph[title].add(lk)

        self.is_indexed = True
        print(f"INFO: Obsidian Vault '{self.vault_path}' 轻量扫描完成。总笔记数: {len(self.notes)}")
        return {
            'total_notes': len(self.notes),
            'total_links': sum(len(v) for v in self.link_graph.values()),
            'indexed_time': datetime.now().isoformat(),
        }

    def _extract_links(self, content: str) -> List[str]:
        link_pattern = r'\[\[([^\]]+?)(?:\|.*?)?\]\]'
        return list(set(re.findall(link_pattern, content)))

    def find_related_notes(self, query: str, top_k: int = 5) -> List[Dict]:
        if not self.searcher:
            print("WARNING: 语义检索器 (FAISS) 未加载或为空，无法执行语义搜索。")
            return []

        if self.searcher.count == 0:
            print("WARNING: FAISS 索引中没有向量，无法执行语义搜索。")
            return []

        hits = self.searcher.search(query, k=max(16, top_k * 4))
        buckets: Dict[Tuple[str, str], Dict[str, Any]] = {}
        for h in hits:
            key = (h.get('title') or '未知', h.get('path'))
            bucket = buckets.setdefault(key, {
                'title': key[0],
                'path': key[1],
                'best_score': -1.0,
                'chunk_ids': [],
                'snippets': [],
                'tags': h.get('tags', []),
            })
            sc = h.get('score', 0.0)
            if sc > bucket['best_score']:
                bucket['best_score'] = sc
            bucket['chunk_ids'].append(h.get('chunk_id'))
            if len(bucket['snippets']) < 3:
                bucket['snippets'].append(f"chunk#{h.get('chunk_id')}")

        agg = sorted(buckets.values(), key=lambda x: x['best_score'], reverse=True)[:top_k]
        out = []
        for a in agg:
            out.append({
                'title': a['title'],
                'path': a['path'],
                'score': f"{a['best_score']:.4f}",
                'match_type': '语义相似（分块聚合）',
                'content_preview': ' | '.join(a['snippets']),
            })
        return out


# ===== Obsidian 工具集 ===== #
class ObsidianTool(BaseTool):
    def _run(self, *args, **kwargs):
        raise NotImplementedError

    async def _arun(self, *args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: self._run(*args, **kwargs))


class NoteSearchTool(ObsidianTool):
    name: str = "search_notes"
    description: str = "在 Obsidian 笔记库中搜索内容，使用 faiss_index 分块语义检索"
    vault_indexer: Optional[Any] = Field(default=None, exclude=True)

    def __init__(self, vault_indexer: Any = None, **kwargs):
        super().__init__(vault_indexer=vault_indexer, **kwargs)

    def _run(self, query: str) -> str:
        if not self.vault_indexer or not self.vault_indexer.is_indexed:
            return "❌ Vault 未索引，请先初始化索引"
        if not self.vault_indexer.searcher:
            return "❌ 未加载 faiss_index，语义搜索功能不可用。请确保 faiss_dir 配置正确且索引文件存在。"
        if self.vault_indexer.searcher.count == 0:
            return "❌ FAISS 索引中没有向量，语义搜索功能不可用。请检查索引是否为空。"

        related_notes = self.vault_indexer.find_related_notes(query, top_k=5)
        if not related_notes:
            return f"🔍 搜索 '{query}' - 未找到相关笔记"

        result = f"🔍 搜索 '{query}' - 找到 {len(related_notes)} 个相关笔记:\n\n"
        for i, note in enumerate(related_notes, 1):
            result += f"{i}. **{note['title']}** ({note['match_type']})\n"
            result += f"   相似度: {note['score']}\n"
            result += f"   片段: {note['content_preview']}\n\n"
        return result


class CreateNoteTool(ObsidianTool):
    name: str = "create_note"
    description: str = "创建新的 Obsidian 笔记，使用分块语义检索自动添加相关笔记链接"
    vault_indexer: Optional[Any] = Field(default=None, exclude=True)

    def __init__(self, vault_indexer: Any = None, **kwargs):
        super().__init__(vault_indexer=vault_indexer, **kwargs)

    def _run(self, query: str) -> str:
        try:
            query_parts = query.split(":", 2)
            if len(query_parts) < 3:
                return "❌ 输入格式错误，应为：标题:内容:文件夹"

            title = query_parts[0].strip()
            content = query_parts[1].strip()
            folder = query_parts[2].strip()

            related_links_section = ""
            if (self.vault_indexer and self.vault_indexer.is_indexed and
                    self.vault_indexer.searcher and self.vault_indexer.searcher.count > 0):
                related_notes = self.vault_indexer.find_related_notes(content, top_k=3)
                if related_notes:
                    related_links = [f"[[{note['title']}]]" for note in related_notes]
                    related_links_section = f"\n\n## 相关笔记\n" + "\n".join(related_links)

            final_content = content + related_links_section

            if not self.vault_indexer or not self.vault_indexer.vault_path or not self.vault_indexer.vault_path.exists():
                return f"❌ Obsidian Vault 路径未设置或不存在，无法创建笔记。"

            base_folder = self.vault_indexer.vault_path / folder
            base_folder.mkdir(parents=True, exist_ok=True)
            note_path = base_folder / f"{title}.md"
            note_path.write_text(final_content, encoding='utf-8')

            link_count = len(related_links_section.split('\n')) - 2 if related_links_section else 0
            return f"✅ 已创建笔记: {title}\n📍 位置: {note_path}\n🔗 自动链接: {link_count} 个相关笔记"
        except Exception as e:
            traceback.print_exc()
            return f"❌ 创建笔记失败: {str(e)}"


class TaskManagerTool(ObsidianTool):
    name: str = "manage_tasks"
    description: str = "管理待办任务（支持：list、add、complete）"

    def _run(self, query: str) -> str:
        try:
            parts = query.split(":", 2)
            action = parts[0].strip()
            task = parts[1].strip() if len(parts) > 1 else None
            due_date = parts[2].strip() if len(parts) > 2 else None
        except Exception:
            return "❌ 输入格式错误，应为：action:task:due_date"

        actions = {
            "list": "📋 列出所有待办任务",
            "add": f"➕ 添加任务: {task}, 截止: {due_date}",
            "complete": f"✅ 完成任务: {task}"
        }
        return actions.get(action, "⚠️ 未知操作，请使用 list/add/complete")


class VaultStatsTool(ObsidianTool):
    name: str = "vault_stats"
    description: str = "获取 Vault 的统计信息（基于轻量扫描）"
    vault_indexer: Optional[Any] = Field(exclude=True)

    def __init__(self, vault_indexer: Any, **kwargs):
        super().__init__(vault_indexer=vault_indexer, **kwargs)

    def _run(self, query: str = "") -> str:
        if not self.vault_indexer.is_indexed:
            return "❌ Vault 未索引，请先初始化索引"

        stats = {
            'total_notes': len(self.vault_indexer.notes),
            'total_links': sum(len(v) for v in self.vault_indexer.link_graph.values()),
            'indexed_time': datetime.now().isoformat()
        }

        result = "📊 **Obsidian Vault 统计报告**\n\n"
        result += f"• 笔记总数: {stats['total_notes']} 篇\n"
        result += f"• 链接总数: {stats['total_links']} 个\n"
        result += f"• 索引时间: {stats['indexed_time']}\n"

        return result


# ===== LLM/Agent 初始化 ===== #
def create_chat_llm(openai_api_key: Optional[str] = None, base_url: Optional[str] = None, model: str = "gpt-4",
                    temperature: float = 0.3) -> Tuple[Any, str]:
    try:
        from langchain_openai import ChatOpenAI as L1ChatOpenAI
        llm = L1ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=openai_api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url or os.getenv("BASE_URL")
        )
        return llm, "langchain_openai.ChatOpenAI (new style)"
    except Exception:
        pass
    try:
        from langchain.chat_models import ChatOpenAI as L2ChatOpenAI
        llm = L2ChatOpenAI(
            model_name=model,
            temperature=temperature,
            openai_api_key=openai_api_key or os.getenv("OPENAI_API_KEY"),
            openai_api_base=base_url or os.getenv("BASE_URL")
        )
        return llm, "langchain.chat_models.ChatOpenAI (legacy style)"
    except Exception:
        pass
    raise RuntimeError("无法创建 ChatOpenAI 实例")


class ProductivityAgent:
    def __init__(self, openai_api_key: Optional[str] = None, vault_path: Optional[str] = None,
                 faiss_dir: Optional[str] = None,
                 embed_backend: str = 'st', embed_model: Optional[str] = None):
        self.vault_indexer = ObsidianVaultIndexer(
            vault_path=vault_path,
            faiss_dir=faiss_dir,
            backend=embed_backend,
            model=embed_model,
        )
        self.vault_indexer.index_vault()

        base_url = os.getenv("BASE_URL") or "https://api5.xhub.chat/v1"
        model_name = os.getenv("MODEL") or "gpt-4"
        try:
            self.llm, info = create_chat_llm(openai_api_key=openai_api_key, base_url=base_url, model=model_name)
            print("LLM 初始化类型:", info)
        except Exception as e:
            print("创建 LLM 时失败:", e)
            raise

        self.tools = self._setup_tools()

        if ConversationBufferMemory is None:
            raise RuntimeError("不可用的 ConversationBufferMemory，请检查 langchain 安装")
        self.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)

        self.system_message = SystemMessage(content=self._get_system_prompt())

        # 获取搜索工具
        search_tool = get_search_tool()

        try:
            self.agent = initialize_agent(
                tools=self.tools + [search_tool],
                llm=self.llm,
                agent_type="chat-conversational-react-description",
                memory=self.memory,
                verbose=True,
                agent_kwargs={"system_message": self.system_message}
            )
        except TypeError:
            print("WARNING: initialize_agent 不支持 system_message 参数，尝试不带此参数初始化。")
            self.agent = initialize_agent(
                tools=self.tools + [search_tool],
                llm=self.llm,
                agent_type="chat-conversational-react-description",
                memory=self.memory,
                verbose=True,
            )

    def _setup_tools(self) -> List[BaseTool]:
        tools = [
            NoteSearchTool(vault_indexer=self.vault_indexer),
            CreateNoteTool(vault_indexer=self.vault_indexer),
            TaskManagerTool(),
            VaultStatsTool(vault_indexer=self.vault_indexer),
        ]
        return tools

    def _get_system_prompt(self) -> str:
        system_prompt = (
            "你是一个个人生产力助手，专门帮助用户管理 Obsidian 笔记和安排工作日程。"
            "已启用 **分块语义检索**（读取 faiss_index）。当创建新笔记时，请基于内容推荐并插入 [[相关笔记]] 链接。"
        )
        return system_prompt

    async def process_request(self, user_input: str) -> str:
        try:
            if hasattr(self.agent, "ainvoke"):
                response = await self.agent.ainvoke({"input": user_input})
                return response.get("output", str(response))
            elif hasattr(self.agent, "arun"):
                response = await self.agent.arun(input=user_input)
                return response
            elif hasattr(self.agent, "invoke"):
                response = self.agent.invoke({"input": user_input})
                return response.get("output", str(response))
            elif hasattr(self.agent, "run"):
                loop = asyncio.get_running_loop()
                response = await loop.run_in_executor(None, lambda: self.agent.run(input=user_input))
                return response
            else:
                return "Agent 不支持 run/arun/invoke/ainvoke 方法"
        except Exception as e:
            traceback.print_exc()
            return f"处理请求时出错: {str(e)}"


# 使用示例
async def main():
    VAULT_PATH = os.getenv("OBSIDIAN_VAULT_PATH")
    FAISS_DIR = os.getenv("FAISS_DIR") or "/Users/macbookair/PycharmProjects/MCP/faiss_index"

    print(f"DEBUG: OBSIDIAN_VAULT_PATH = {VAULT_PATH}")
    print(f"DEBUG: FAISS_DIR = {FAISS_DIR}")
    print(f"DEBUG: EMBED_BACKEND = {os.getenv('EMBED_BACKEND') or 'st'}")
    print(f"DEBUG: EMBED_MODEL = {os.getenv('EMBED_MODEL') or 'sentence-transformers/all-MiniLM-L6-v2'}")
    print(f"DEBUG: OPENAI_API_KEY (exists) = {bool(os.getenv('OPENAI_API_KEY'))}")
    print(f"DEBUG: BASE_URL = {os.getenv('BASE_URL')}")

    if not VAULT_PATH or not Path(VAULT_PATH).exists():
        print(f"WARNING: OBSIDIAN_VAULT_PATH ('{VAULT_PATH}') 未设置或不存在。部分功能（如创建笔记）可能受限。")
        vault_path_for_agent = None
    else:
        vault_path_for_agent = VAULT_PATH

    agent = ProductivityAgent(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        vault_path=vault_path_for_agent,
        faiss_dir=FAISS_DIR,
        embed_backend=os.getenv('EMBED_BACKEND') or 'st',
        embed_model=os.getenv('EMBED_MODEL') or None,
    )

    tests = [
        "帮我搜索关于 sora2 的资料",
        "创建一篇关于检索增强生成的笔记:写一段介绍分块检索的原理:notes",
        "列出所有待办任务",
        "添加任务:完成报告:明天",
        "获取 Vault 统计信息",
        "搜索 DuckDuckGo:2024年热门AI模型"
    ]

    for i, case in enumerate(tests, 1):
        print(f"\n==== 测试 {i} ====")
        print(f"用户输入: {case}")
        resp = await agent.process_request(case)
        print(f"Agent 回复:\n{resp}")


if __name__ == "__main__":
    asyncio.run(main())
def get_tools(vault_indexer=None, **kwargs):
    """供 ToolRegistry 调用的工厂函数"""
    return [
        NoteSearchTool(vault_indexer=vault_indexer),
        CreateNoteTool(vault_indexer=vault_indexer),
        TaskManagerTool(),
        VaultStatsTool(vault_indexer=vault_indexer)
    ]
