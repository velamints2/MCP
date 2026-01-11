import os
import logging
from pathlib import Path
from typing import List, Dict, Any
import numpy as np

logger = logging.getLogger(__name__)

def run(query: str, k: int = 5) -> str:
    """执行语义检索技能"""
    try:
        # 尝试导入 faiss，如果失败则提供备选方案
        try:
            import faiss
            from faiss import read_index
            has_faiss = True
        except ImportError:
            logger.warning("⚠️ faiss 模块未安装，将使用基于关键词的检索")
            has_faiss = False
            
        if not has_faiss:
            # 备选方案：基于关键词的简单检索
            return run_keyword_search(query, k)
        
        # 1. 确定索引路径
        faiss_dir = os.getenv("FAISS_DIR") or "Agent_test/faiss_index"
        index_path = Path(faiss_dir)
        
        if not (index_path / "index.faiss").exists():
            return f"❌ FAISS 索引未在路径 {index_path} 找到。请先构建索引。"

        # 2. 加载元数据和索引
        import json
        with open(index_path / 'meta.json', 'r', encoding='utf-8') as f:
            meta = json.load(f)
            
        index = read_index(str(index_path / 'index.faiss'))
        items = meta['items']
        count = meta['count']

        # 3. 初始化 Embedding 后端 (复用配置)
        from second_brain.core.embeddings import OpenAIEmbeddingBackend, SentenceTransformerBackend
        
        backend_type = os.getenv("EMBED_BACKEND", "st")
        if backend_type == "openai":
            embedder = OpenAIEmbeddingBackend()
        else:
            embedder = SentenceTransformerBackend()

        # 4. 执行检索
        vec = np.array(embedder.embed([query])[0], dtype='float32')
        faiss.normalize_L2(vec.reshape(1, -1))
        
        D, I = index.search(vec.reshape(1, -1), min(k, count))
        
        results = []
        for i, (score, idx) in enumerate(zip(D[0], I[0])):
            if int(idx) < 0: continue
            item = items[int(idx)]
            results.append(f"### {i+1}. [[{item['title']}]] (score: {score:.3f})\n- Path: `{item['path']}`\n- Snippet: {item['content'][:200]}...")

        if not results:
            return "🔍 未找到高度相关的笔记内容。"

        header = f"🔍 找到 {len(results)} 条相关匹配:\n\n"
        return header + "\n\n".join(results)

    except Exception as e:
        logger.error(f"semantic-search 执行失败: {e}")
        return f"❌ 检索失败: {str(e)}"


def run_keyword_search(query: str, k: int = 5) -> str:
    """
    备选方案：当 faiss 不可用时，使用基于关键词的简单检索。
    """
    try:
        from pathlib import Path
        import json
        
        # 查找笔记目录
        vault_path = os.getenv("OBSIDIAN_VAULT_PATH") or Path.home() / "Obsidian Vault"
        notes_dir = Path(vault_path) / "notes"
        
        if not notes_dir.exists():
            return "⚠️ 笔记目录不存在，跳过关键词检索。"
        
        # 扫描笔记并进行关键词匹配
        results = []
        for note_file in notes_dir.glob("*.md"):
            try:
                content = note_file.read_text(encoding='utf-8')
                # 简单的关键词匹配（可改为模糊匹配）
                if any(word in content.lower() for word in query.lower().split()):
                    title = note_file.stem
                    snippet = content[:200]
                    results.append(f"### {title}\n- Path: `{note_file.name}`\n- Snippet: {snippet}...")
            except Exception as e:
                logger.debug(f"读取 {note_file} 失败: {e}")
        
        if not results:
            return "🔍 未找到匹配的笔记内容（使用关键词检索）。"
        
        results = results[:k]  # 限制结果数量
        header = f"🔍 基于关键词找到 {len(results)} 条匹配:\n\n"
        return header + "\n\n".join(results)
        
    except Exception as e:
        logger.error(f"keyword_search 执行失败: {e}")
        return f"⚠️ 关键词检索失败: {str(e)}"

