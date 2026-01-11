import os
import asyncio
from typing import List, Any, Tuple, Optional, Dict, Set, Type
from datetime import datetime
import json
import traceback
from pathlib import Path
import re
from collections import defaultdict, Counter
import numpy as np

try:
    import faiss
    from faiss import read_index

    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    print("警告: faiss 未安装，向量搜索功能将不可用")

try:
    from sentence_transformers import SentenceTransformer

    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("警告: sentence-transformers 未安装")

# LangChain 相关导入
try:
    from langchain_community.tools import DuckDuckGoSearchRun
    from langchain.agents import initialize_agent, AgentType
    from langchain.tools import BaseTool
    from langchain.memory import ConversationBufferMemory
    from langchain_core.messages import SystemMessage

    LANGCHAIN_AVAILABLE = True
except ImportError as e:
    print(f"❌ LangChain 导入失败: {e}")
    LANGCHAIN_AVAILABLE = False

from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

try:
    import ddgs

    DUCKDUCKGO_AVAILABLE = True
except ImportError:
    DUCKDUCKGO_AVAILABLE = False
    print("警告: ddgs 包未安装，DuckDuckGo 搜索功能将不可用。请运行: pip install ddgs")


# ===== 参数模型定义 ===== #
class NoteSearchInput(BaseModel):
    query: str = Field(description="The search query text for Obsidian notes.")


class CreateNoteInput(BaseModel):
    query: str = Field(
        description="The note content, either in JSON format like {\"title\": \"标题\", \"content\": \"内容\"} or simple format \"标题:内容\".")


class TaskManagerInput(BaseModel):
    query: str = Field(
        description="The task management command, e.g., 'list', 'list all', 'add:任务描述:截止日期', 'complete:任务ID', 'delete:任务ID'.")


class VaultStatsInput(BaseModel):
    query: str = Field(default="",
                       description="Optional. Can be an empty string, as this tool doesn't require specific input.")


class DuckDuckGoSearchInput(BaseModel):
    query: str = Field(description="The search query string for DuckDuckGo.")


# ===== 增强的 Embedding 后端 ===== #
class EnhancedEmbeddingBackend:
    def __init__(self, model: str, backend_type: str = 'st'):
        self.model_name = model
        self.backend_type = backend_type
        self._initialize_backend()

    def _initialize_backend(self):
        """初始化 embedding 后端"""
        try:
            if self.backend_type == 'st':
                if not SENTENCE_TRANSFORMERS_AVAILABLE:
                    raise ImportError("sentence-transformers 未安装")
                self._init_sentence_transformers()
            elif self.backend_type == 'openai':
                self._init_openai()
            elif self.backend_type == 'ollama':
                self._init_ollama()
            else:
                raise ValueError(f"不支持的 backend 类型: {self.backend_type}")
        except Exception as e:
            print(f"❌ Embedding 后端初始化失败: {e}")
            raise

    def _init_sentence_transformers(self):
        """初始化 SentenceTransformers"""
        print(f"DEBUG: 初始化 SentenceTransformer - {self.model_name}")
        try:
            self.model = SentenceTransformer(self.model_name)
            print(f"✅ 模型加载成功: {self.model_name}")
        except Exception as e:
            raise RuntimeError(f"❌ 模型加载失败: {e}")

    def _init_openai(self):
        """初始化 OpenAI Embedding"""
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise RuntimeError('OPENAI_API_KEY 未设置')

        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=api_key)
            print("✅ OpenAI 客户端初始化成功")
        except Exception as e:
            raise RuntimeError(f"OpenAI 客户端初始化失败: {e}")

    def _init_ollama(self):
        """初始化 Ollama Embedding"""
        self.host = os.getenv('OLLAMA_HOST', 'http://localhost:11434').rstrip('/')
        print(f"✅ Ollama 配置完成: {self.host}")

    def embed(self, texts: List[str]) -> List[List[float]]:
        """生成 embedding"""
        if not texts:
            return []

        try:
            if self.backend_type == 'st':
                return self._embed_st(texts)
            elif self.backend_type == 'openai':
                return self._embed_openai(texts)
            elif self.backend_type == 'ollama':
                return self._embed_ollama(texts)
        except Exception as e:
            print(f"❌ Embedding 生成失败: {e}")
            # 返回零向量作为降级方案
            return [[0.0] * 384 for _ in texts]

    def _embed_st(self, texts: List[str]) -> List[List[float]]:
        """使用 SentenceTransformers 生成 embedding"""
        embeddings = self.model.encode(
            texts,
            batch_size=8,
            show_progress_bar=False,
            normalize_embeddings=True
        )
        return [emb.tolist() for emb in embeddings]

    def _embed_openai(self, texts: List[str]) -> List[List[float]]:
        """使用 OpenAI 生成 embedding"""
        embeddings = []
        batch_size = 16

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            response = self.client.embeddings.create(
                model=self.model_name,
                input=batch
            )
            embeddings.extend([data.embedding for data in response.data])

        return embeddings

    def _embed_ollama(self, texts: List[str]) -> List[List[float]]:
        """使用 Ollama 生成 embedding"""
        import requests
        embeddings = []
        url = f"{self.host}/api/embeddings"

        for text in texts:
            try:
                response = requests.post(
                    url,
                    json={
                        "model": self.model_name,
                        "prompt": text
                    },
                    timeout=60
                )
                response.raise_for_status()
                result = response.json()
                embeddings.append(result.get("embedding", [0.0] * 384))
            except Exception as e:
                print(f"❌ Ollama embedding 失败: {e}")
                embeddings.append([0.0] * 384)

        return embeddings


# ===== 增强的 FAISS 检索器 ===== #
class EnhancedFaissSearcher:
    """增强的 FAISS 检索器，提供更好的错误处理和性能"""

    def __init__(self, index_dir: str, embed_backend: EnhancedEmbeddingBackend):
        self.index_dir = Path(index_dir)
        self.backend = embed_backend
        self.index = None
        self.metadata = {}
        self.is_loaded = False

        self._load_index()

    def _load_index(self):
        """加载 FAISS 索引和元数据"""
        try:
            # 检查必要文件
            if not self.index_dir.exists():
                raise FileNotFoundError(f"FAISS 索引目录不存在: {self.index_dir}")

            meta_file = self.index_dir / 'meta.json'
            index_file = self.index_dir / 'index.faiss'

            if not meta_file.exists():
                raise FileNotFoundError(f"元数据文件不存在: {meta_file}")
            if not index_file.exists():
                raise FileNotFoundError(f"索引文件不存在: {index_file}")

            # 加载元数据
            with open(meta_file, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)

            self.items = self.metadata.get('items', [])
            self.dim = self.metadata.get('dim', 384)
            self.count = self.metadata.get('count', 0)

            # 加载索引
            self.index = read_index(str(index_file))
            self.is_loaded = True

            print(f"✅ FAISS 索引加载成功: {self.count} 个向量, 维度: {self.dim}")

        except Exception as e:
            print(f"❌ FAISS 索引加载失败: {e}")
            self.is_loaded = False

    def search(self, query: str, k: int = 8, score_threshold: float = 0.3) -> List[Dict[str, Any]]:
        """执行搜索，支持分数阈值"""
        if not self.is_loaded or self.count == 0:
            return []

        try:
            # 生成查询向量
            query_vector = np.array(self.backend.embed([query])[0], dtype='float32')
            faiss.normalize_L2(query_vector.reshape(1, -1))

            # 执行搜索
            D, I = self.index.search(query_vector.reshape(1, -1), min(k * 2, self.count))

            # 处理结果
            results = []
            for score, idx in zip(D[0], I[0]):
                if idx < 0 or idx >= len(self.items) or score < score_threshold:
                    continue

                item = dict(self.items[int(idx)])
                item['score'] = float(score)
                results.append(item)

            # 按分数排序并返回前k个
            results.sort(key=lambda x: x['score'], reverse=True)
            return results[:k]

        except Exception as e:
            print(f"❌ 搜索执行失败: {e}")
            return []


# ===== 真实的任务管理系统 ===== #
class TaskManager:
    """真实的任务管理器，支持持久化存储"""

    def __init__(self, storage_path: Optional[str] = None):
        self.storage_path = Path(storage_path) if storage_path else Path("tasks.json")
        self.tasks = self._load_tasks()

    def _load_tasks(self) -> List[Dict]:
        """从文件加载任务"""
        try:
            if self.storage_path.exists():
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"❌ 加载任务失败: {e}")
        return []

    def _save_tasks(self):
        """保存任务到文件"""
        try:
            with open(self.storage_path, 'w', encoding='utf-8') as f:
                json.dump(self.tasks, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"❌ 保存任务失败: {e}")

    def add_task(self, description: str, due_date: Optional[str] = None) -> str:
        """添加新任务"""
        task_id = len(self.tasks) + 1
        task = {
            'id': task_id,
            'description': description,
            'due_date': due_date,
            'created_at': datetime.now().isoformat(),
            'completed': False
        }
        self.tasks.append(task)
        self._save_tasks()

        due_info = f", 截止日期: {due_date}" if due_date else ""
        return f"✅ 已添加任务: {description}{due_info} (ID: {task_id})"

    def list_tasks(self, show_completed: bool = False) -> str:
        """列出任务"""
        if not self.tasks:
            return "📝 暂无待办任务"

        filtered_tasks = [t for t in self.tasks if show_completed or not t['completed']]
        if not filtered_tasks:
            return "🎉 所有任务已完成！" if not show_completed else "📝 暂无任务"

        result = ["📋 任务列表:"]
        for task in filtered_tasks:
            status = "✅" if task['completed'] else "⏳"
            due_info = f" | 截止: {task['due_date']}" if task['due_date'] else ""
            result.append(f"{status} [{task['id']}] {task['description']}{due_info}")

        return "\n".join(result)

    def complete_task(self, task_id: int) -> str:
        """完成任务"""
        for task in self.tasks:
            if task['id'] == task_id:
                if task['completed']:
                    return f"ℹ️ 任务 {task_id} 已完成"
                task['completed'] = True
                task['completed_at'] = datetime.now().isoformat()
                self._save_tasks()
                return f"✅ 已完成任务: {task['description']}"
        return f"❌ 未找到任务 ID: {task_id}"

    def delete_task(self, task_id: int) -> str:
        """删除任务"""
        for i, task in enumerate(self.tasks):
            if task['id'] == task_id:
                removed_desc = task['description']
                self.tasks.pop(i)
                self._save_tasks()
                return f"🗑️ 已删除任务: {removed_desc}"
        return f"❌ 未找到任务 ID: {task_id}"


# ===== 优化的 Obsidian 索引器 ===== #
class OptimizedObsidianIndexer:
    """优化的 Obsidian 索引器，提供更好的性能和错误处理"""

    def __init__(self, vault_path: Optional[str], faiss_dir: Optional[str] = None,
                 backend: str = 'st', model: Optional[str] = None):
        self.vault_path = Path(vault_path) if vault_path else None
        self.notes: List[Dict] = []
        self.link_graph: Dict[str, Set[str]] = defaultdict(set)
        self.is_indexed = False

        # 初始化 embedding 后端
        self.embedder = EnhancedEmbeddingBackend(
            model=model or 'sentence-transformers/all-MiniLM-L6-v2',
            backend_type=backend
        )

        # 初始化检索器
        self.searcher = None
        if faiss_dir:
            try:
                self.searcher = EnhancedFaissSearcher(faiss_dir, self.embedder)
            except Exception as e:
                print(f"❌ 检索器初始化失败: {e}")

    def index_vault(self) -> Dict[str, Any]:
        """索引 Vault，提供进度反馈"""
        if not self.vault_path or not self.vault_path.exists():
            print(f"⚠️ Vault 路径不存在: {self.vault_path}")
            self.is_indexed = True
            return {"total_notes": 0, "total_links": 0}

        md_files = list(self.vault_path.rglob('*.md'))
        print(f"🔍 扫描到 {len(md_files)} 个 Markdown 文件")

        for i, md_file in enumerate(md_files):
            if i % 10 == 0:  # 每10个文件打印一次进度
                print(f"📄 索引进度: {i + 1}/{len(md_files)}")

            try:
                content = md_file.read_text(encoding='utf-8', errors='ignore')
                title = md_file.stem
                links = self._extract_links(content)

                self.notes.append({
                    'path': str(md_file),
                    'title': title,
                    'folder': str(md_file.parent.relative_to(self.vault_path)),
                    'explicit_links': links,
                    'size': len(content),
                    'modified_time': md_file.stat().st_mtime
                })

                for link in links:
                    self.link_graph[title].add(link)

            except Exception as e:
                print(f"⚠️ 处理文件失败 {md_file}: {e}")

        self.is_indexed = True
        print(f"✅ Vault 索引完成: {len(self.notes)} 篇笔记, {sum(len(v) for v in self.link_graph.values())} 个链接")

        return {
            'total_notes': len(self.notes),
            'total_links': sum(len(v) for v in self.link_graph.values()),
            'indexed_time': datetime.now().isoformat()
        }

    def _extract_links(self, content: str) -> List[str]:
        """提取链接，支持多种格式"""
        patterns = [
            r'\[\[([^\]]+?)(?:\|.*?)?\]\]',  # [[链接]] 或 [[链接|别名]]
            r'\[([^\]]+)\]\(([^)]+)\)',  # [文本](链接)
        ]

        links = []
        for pattern in patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                if isinstance(match, tuple):
                    links.append(match[1] if match[1] else match[0])
                else:
                    links.append(match)

        return list(set(links))

    def find_related_notes(self, query: str, top_k: int = 5) -> List[Dict]:
        """查找相关笔记，支持分块聚合"""
        if not self.searcher or not self.searcher.is_loaded:
            return []

        hits = self.searcher.search(query, k=top_k * 3)
        if not hits:
            return []

        # 按笔记聚合结果
        note_scores = defaultdict(list)
        for hit in hits:
            note_title = hit.get('title', '未知')
            note_scores[note_title].append(hit['score'])

        # 计算每个笔记的最高分和平均分
        aggregated = []
        for title, scores in note_scores.items():
            best_score = max(scores)
            avg_score = sum(scores) / len(scores)

            # 找到对应的笔记信息
            note_info = next((n for n in self.notes if n['title'] == title), None)
            if note_info:
                aggregated.append({
                    'title': title,
                    'path': note_info['path'],
                    'best_score': best_score,
                    'avg_score': avg_score,
                    'match_count': len(scores),
                    'match_type': '语义相似'
                })

        # 按最佳分数排序
        aggregated.sort(key=lambda x: x['best_score'], reverse=True)
        return aggregated[:top_k]


# ===== 增强的工具集 ===== #
class EnhancedBaseTool(BaseTool):
    """增强的基础工具类"""

    def _run(self, *args, **kwargs):
        raise NotImplementedError

    async def _arun(self, *args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: self._run(*args, **kwargs))


class EnhancedNoteSearchTool(EnhancedBaseTool):
    """增强的笔记搜索工具"""

    name: str = "search_notes"
    description: str = (
        "在 Obsidian 笔记库中搜索相关内容。输入搜索查询文本，例如 '机器学习原理' 或 'Python 教程'。"
        "工具会返回最相关的笔记及其相似度分数。"
    )
    indexer: Optional[OptimizedObsidianIndexer] = Field(default=None, exclude=True)
    args_schema: Type[BaseModel] = NoteSearchInput

    def __init__(self, indexer: OptimizedObsidianIndexer = None, **kwargs):
        super().__init__(indexer=indexer, **kwargs)

    def _run(self, query: str) -> str:
        if not self.indexer:
            return "❌ 索引器未初始化"

        if not self.indexer.searcher or not self.indexer.searcher.is_loaded:
            return "❌ 搜索功能不可用，请检查 FAISS 索引"

        try:
            results = self.indexer.find_related_notes(query, top_k=5)
            if not results:
                return "🔍 未找到相关笔记"

            formatted = ["找到以下相关笔记："]
            for i, result in enumerate(results, 1):
                formatted.append(
                    f"{i}. **{result['title']}** (相似度: {result['best_score']:.3f})\n"
                    f"   路径: {result['path']}\n"
                    f"   匹配数: {result['match_count']} 个片段"
                )

            return "\n".join(formatted)

        except Exception as e:
            return f"❌ 搜索失败: {str(e)}"


class JSONCreateNoteTool(EnhancedBaseTool):
    name: str = "create_note"
    description: str = (
        "创建新的 Obsidian 笔记。输入必须是一个字符串，该字符串可以是以下两种格式之一：\n"
        "1. 一个完整的 JSON 字符串，例如: '{\"title\": \"标题\", \"content\": \"内容\"}'\n"  # 注意这里用单引号包裹 JSON 字符串
        "2. 一个简单格式的字符串: '标题:内容'\n"
        "所有笔记都创建在根目录下，不需要文件夹参数。\n"
        "示例1: '{\"title\": \"机器学习笔记\", \"content\": \"这是关于机器学习的内容\"}'\n"
        "示例2: '机器学习笔记:这是关于机器学习的内容'"
    )
    indexer: Optional[OptimizedObsidianIndexer] = Field(default=None, exclude=True)
    args_schema: Type[BaseModel] = CreateNoteInput

    def __init__(self, indexer: OptimizedObsidianIndexer = None, **kwargs):
        super().__init__(indexer=indexer, **kwargs)

    def _run(self, query: str) -> str:
        try:
            title = ""
            content = ""

            # 尝试解析 JSON 格式
            try:
                data = json.loads(query)
                title = data.get('title', '').strip()
                content = data.get('content', '').strip()
            except (json.JSONDecodeError, AttributeError):
                # 如果不是 JSON，尝试简单格式 "标题:内容"
                parts = query.split(':', 1)
                if len(parts) >= 2:
                    title = parts[0].strip()
                    content = parts[1].strip()
                else:
                    return "❌ 输入格式错误，请使用 JSON 格式或 '标题:内容' 格式"

            if not title:
                return "❌ 标题不能为空"
            if not content:
                return "❌ 内容不能为空"

            # 清理文件名，移除非法字符
            clean_title = re.sub(r'[<>:"/\\|?*]', '', title)

            # 生成相关链接
            related_links = ""
            if self.indexer and self.indexer.searcher and self.indexer.searcher.is_loaded:
                related_notes = self.indexer.find_related_notes(content, top_k=3)
                if related_notes:
                    links = [f"[[{note['title']}]]" for note in related_notes]
                    related_links = f"\n\n## 相关笔记\n" + "\n".join(links)

            # 创建笔记 - 所有文件都在根目录
            final_content = content + related_links

            if not self.indexer or not self.indexer.vault_path:
                return "❌ Vault 路径未设置"

            # 直接在vault根目录创建文件，不创建子文件夹
            note_path = self.indexer.vault_path / f"{clean_title}.md"
            note_path.write_text(final_content, encoding='utf-8')

            link_count = len(related_notes) if related_links else 0
            return f"✅ 已创建笔记: {clean_title}\n📍 位置: {note_path}\n🔗 自动链接: {link_count} 个相关笔记"

        except Exception as e:
            return f"❌ 创建笔记失败: {str(e)}"


class RealTaskManagerTool(EnhancedBaseTool):
    """真实的任务管理工具"""

    name: str = "manage_tasks"
    description: str = (
        "管理待办任务。支持操作: "
        "'list' - 列出未完成任务, "
        "'list all' - 列出所有任务, "
        "'add:任务描述:截止日期' - 添加任务, "
        "'complete:任务ID' - 完成任务, "
        "'delete:任务ID' - 删除任务"
    )
    task_manager: TaskManager = Field(default_factory=TaskManager)
    args_schema: Type[BaseModel] = TaskManagerInput

    def _run(self, query: str) -> str:
        try:
            parts = query.split(":", 1)
            action = parts[0].strip().lower()

            if action == "list":
                show_all = len(parts) > 1 and parts[1].strip().lower() == "all"
                return self.task_manager.list_tasks(show_completed=show_all)

            elif action == "add":
                if len(parts) < 2:
                    return "❌ 添加任务格式: add:任务描述:截止日期"

                task_parts = parts[1].split(":", 1)
                description = task_parts[0].strip()
                due_date = task_parts[1].strip() if len(task_parts) > 1 else None

                return self.task_manager.add_task(description, due_date)

            elif action == "complete":
                if len(parts) < 2:
                    return "❌ 完成任务格式: complete:任务ID"

                try:
                    task_id = int(parts[1].strip())
                    return self.task_manager.complete_task(task_id)
                except ValueError:
                    return "❌ 任务ID必须是数字"

            elif action == "delete":
                if len(parts) < 2:
                    return "❌ 删除任务格式: delete:任务ID"

                try:
                    task_id = int(parts[1].strip())
                    return self.task_manager.delete_task(task_id)
                except ValueError:
                    return "❌ 任务ID必须是数字"

            else:
                return "❌ 未知操作，支持: list, add, complete, delete"

        except Exception as e:
            return f"❌ 任务操作失败: {str(e)}"


class EnhancedVaultStatsTool(EnhancedBaseTool):
    """增强的 Vault 统计工具"""

    name: str = "vault_stats"
    description: str = "获取 Obsidian Vault 的详细统计信息"
    indexer: OptimizedObsidianIndexer = Field(exclude=True)
    args_schema: Type[BaseModel] = VaultStatsInput

    def __init__(self, indexer: OptimizedObsidianIndexer, **kwargs):
        super().__init__(indexer=indexer, **kwargs)

    def _run(self, query: str = "") -> str:
        if not self.indexer.is_indexed:
            return "❌ Vault 未索引"

        stats = {
            'total_notes': len(self.indexer.notes),
            'total_links': sum(len(v) for v in self.indexer.link_graph.values()),
            'total_folders': len(set(note['folder'] for note in self.indexer.notes)),
            'avg_note_size': sum(note['size'] for note in self.indexer.notes) / len(
                self.indexer.notes) if self.indexer.notes else 0,
            'search_available': self.indexer.searcher and self.indexer.searcher.is_loaded
        }

        result = [
            "📊 **Obsidian Vault 详细统计**",
            f"• 笔记总数: {stats['total_notes']} 篇",
            f"• 链接总数: {stats['total_links']} 个",
            f"• 文件夹数: {stats['total_folders']} 个",
            f"• 平均笔记大小: {stats['avg_note_size']:.0f} 字符",
            f"• 搜索功能: {'✅ 可用' if stats['search_available'] else '❌ 不可用'}",
            f"• 索引时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ]

        return "\n".join(result)


class EnhancedDuckDuckGoSearchTool(EnhancedBaseTool):
    """增强的 DuckDuckGo 搜索工具"""

    name: str = "duckduckgo_search"
    description: str = "使用 DuckDuckGo 搜索网络信息。输入搜索查询。"
    args_schema: Type[BaseModel] = DuckDuckGoSearchInput

    def _run(self, query: str) -> str:
        if not DUCKDUCKGO_AVAILABLE:
            return "❌ DuckDuckGo 搜索不可用，请安装: pip install ddgs"

        try:
            results = []
            with ddgs.DDGS() as ddgs_instance:
                for result in ddgs_instance.text(query, max_results=5):
                    results.append({
                        'title': result.get('title', '无标题'),
                        'url': result.get('href', '#'),
                        'snippet': result.get('body', '无描述')
                    })

            if not results:
                return "🔍 未找到相关搜索结果"

            formatted = ["🌐 **DuckDuckGo 搜索结果:**"]
            for i, result in enumerate(results, 1):
                formatted.append(
                    f"{i}. **{result['title']}**\n"
                    f"   🔗 {result['url']}\n"
                    f"   📝 {result['snippet'][:100]}..."
                )

            return "\n\n".join(formatted)

        except Exception as e:
            return f"❌ 搜索失败: {str(e)}"


# ===== 优化的 Agent 系统 ===== #
def create_enhanced_chat_llm(openai_api_key: Optional[str] = None, base_url: Optional[str] = None,
                             model: str = "gpt-3.5-turbo", temperature: float = 0.3) -> Tuple[Any, str]:
    """创建增强的 LLM 实例"""
    try:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=openai_api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url or os.getenv("BASE_URL", "https://api.openai.com/v1"),
            timeout=60,
            max_retries=2
        )
        return llm, "langchain_openai.ChatOpenAI"
    except Exception as e:
        print(f"❌ 创建 LLM 失败: {e}")
        # 尝试备用方案
        try:
            from langchain.chat_models import ChatOpenAI
            llm = ChatOpenAI(
                model_name=model,
                temperature=temperature,
                openai_api_key=openai_api_key,
                timeout=60
            )
            return llm, "langchain.chat_models.ChatOpenAI"
        except Exception as e2:
            raise RuntimeError(f"所有 LLM 初始化尝试都失败了: {e2}")


class EnhancedProductivityAgent:
    """增强的生产力助手"""

    def __init__(self, openai_api_key: Optional[str] = None, vault_path: Optional[str] = None,
                 faiss_dir: Optional[str] = None, embed_backend: str = 'st',
                 embed_model: Optional[str] = None):

        if not LANGCHAIN_AVAILABLE:
            raise RuntimeError("LangChain 不可用，请安装: pip install langchain langchain-community")

        # 检查必要的环境变量
        if not openai_api_key and not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY 未设置")

        # 初始化索引器
        self.indexer = OptimizedObsidianIndexer(
            vault_path=vault_path,
            faiss_dir=faiss_dir,
            backend=embed_backend,
            model=embed_model or 'sentence-transformers/all-MiniLM-L6-v2',
        )

        # 异步索引（避免阻塞）
        import threading
        def index_in_background():
            try:
                self.indexer.index_vault()
            except Exception as e:
                print(f"⚠️ 后台索引失败: {e}")

        index_thread = threading.Thread(target=index_in_background)
        index_thread.daemon = True
        index_thread.start()

        # 初始化 LLM
        base_url = os.getenv("BASE_URL")
        model_name = os.getenv("MODEL", "gpt-3.5-turbo")

        self.llm, llm_info = create_enhanced_chat_llm(
            openai_api_key=openai_api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url,
            model=model_name
        )
        print(f"✅ LLM 初始化: {llm_info}")

        # 初始化工具
        self.tools = self._setup_tools()

        # 初始化记忆
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            max_token_limit=2000
        )

        # 系统提示
        self.system_message = SystemMessage(content=self._get_enhanced_system_prompt())

        # 初始化 Agent - 使用兼容的方式
        try:
            self.agent = initialize_agent(
                tools=self.tools,
                llm=self.llm,
                agent=AgentType.CHAT_CONVERSATIONAL_REACT_DESCRIPTION,
                memory=self.memory,
                verbose=True,
                handle_parsing_errors=True,
                agent_kwargs={
                    "system_message": self.system_message,
                }
            )
            print("✅ Agent 初始化成功")
        except Exception as e:
            print(f"❌ Agent 初始化失败: {e}")
            # 简化版本作为备选
            try:
                self.agent = initialize_agent(
                    tools=self.tools,
                    llm=self.llm,
                    agent=AgentType.CHAT_CONVERSATIONAL_REACT_DESCRIPTION,
                    memory=self.memory,
                    verbose=True,
                    handle_parsing_errors=True
                )
                print("✅ Agent 初始化成功（简化版）")
            except Exception as e2:
                raise RuntimeError(f"Agent 初始化完全失败: {e2}")

    def _setup_tools(self) -> List[BaseTool]:
        """设置工具集"""
        tools = []

        # 只有索引器可用时才添加笔记相关工具
        if self.indexer and self.indexer.vault_path:
            tools.extend([
                EnhancedNoteSearchTool(indexer=self.indexer),
                JSONCreateNoteTool(indexer=self.indexer),
                EnhancedVaultStatsTool(indexer=self.indexer),
            ])
        else:
            print("⚠️ Vault 路径未设置，跳过笔记相关工具")

        # 添加任务管理和搜索工具
        tools.extend([
            RealTaskManagerTool(),
            EnhancedDuckDuckGoSearchTool(),
        ])

        return tools

    def _get_enhanced_system_prompt(self) -> str:
        """获取增强的系统提示"""
        return """你是一个智能个人生产力助手，专门帮助用户管理 Obsidian 笔记、安排任务和搜索信息。

可用工具:
- search_notes: 在 Obsidian 笔记中搜索相关内容
- create_note: 创建新笔记，输入可以是 JSON 格式 {"title": "标题", "content": "内容"} 或简单格式 "标题:内容"
- manage_tasks: 管理待办任务，支持添加、完成、删除、列出任务
- vault_stats: 获取笔记库统计信息  
- duckduckgo_search: 搜索网络信息

请根据用户需求选择合适的工具，并提供有帮助的回复。"""

    async def process_request(self, user_input: str) -> str:
        """处理用户请求"""
        try:
            # 简化处理逻辑
            if hasattr(self.agent, 'run'):
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(None, lambda: self.agent.run(input=user_input))
                return result
            else:
                return "❌ Agent 未正确初始化"

        except Exception as e:
            error_msg = f"❌ 处理请求时出错: {str(e)}"
            print(f"详细错误: {traceback.format_exc()}")
            return error_msg


# ===== 修复的主程序 ===== #
async def main():
    """主测试程序"""
    # 环境变量设置
    VAULT_PATH = os.getenv("OBSIDIAN_VAULT_PATH")
    FAISS_DIR = os.getenv("FAISS_DIR")

    if not FAISS_DIR and VAULT_PATH:
        FAISS_DIR = Path(VAULT_PATH) / "faiss_index"
    elif not FAISS_DIR:
        FAISS_DIR = Path("./faiss_index")

    print(f"🔧 配置信息:")
    print(f"   Vault 路径: {VAULT_PATH or '未设置'}")
    print(f"   FAISS 目录: {FAISS_DIR}")
    print(f"   OpenAI Key: {'✅ 已设置' if os.getenv('OPENAI_API_KEY') else '❌ 未设置'}")

    try:
        # 初始化 Agent
        agent = EnhancedProductivityAgent(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            vault_path=VAULT_PATH,
            faiss_dir=str(FAISS_DIR),
            embed_backend=os.getenv('EMBED_BACKEND', 'st'),
            embed_model=os.getenv('EMBED_MODEL')
        )

        # 更简单的测试用例
        test_cases = [
            "你好，请介绍一下你自己",
            "列出我的任务",
            "添加任务：完成周报",
            "显示统计信息",
            '创建笔记：\'{"title": "测试笔记", "content": "这是一个测试笔记的内容"}\'',
            "搜索笔记：机器学习"
        ]

        print("\n" + "=" * 50)
        print("🧪 开始测试增强版 Agent")
        print("=" * 50)

        for i, test_case in enumerate(test_cases, 1):
            print(f"\n🔹 测试 {i}: {test_case}")
            try:
                response = await agent.process_request(test_case)
                print(f"🤖 回复: {response}")
            except Exception as e:
                print(f"❌ 测试失败: {e}")
            print("-" * 50)

    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        print(f"详细错误: {traceback.format_exc()}")


if __name__ == "__main__":
    asyncio.run(main())