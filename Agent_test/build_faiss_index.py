import os
import json
import time
import requests
import numpy as np
from pathlib import Path
from datetime import datetime
from sentence_transformers import SentenceTransformer
import faiss
from tqdm import tqdm
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# --- 配置参数 ---
PROJECT_ROOT = Path(__file__).parent.parent
VAULT_PATH = Path(os.getenv("OBSIDIAN_VAULT_PATH") or "/Users/macbookair/Obsidian Vault")
OUT_DIR = Path(os.getenv("FAISS_DIR") or PROJECT_ROOT / "faiss_index")
MODEL = os.getenv("EMBED_MODEL") or "sentence-transformers/all-MiniLM-L6-v2"
VECTORS_PATH = OUT_DIR / "vectors.npy"

# 网络配置
os.environ.setdefault("HF_HUB_DISABLE_HEAD_REQUESTS", "1")
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "120")


def create_session_with_retries():
    """创建带有重试机制的会话"""
    session = requests.Session()
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def load_model_with_retry(model_name, max_retries=3):
    """带有重试机制的模型加载"""
    for attempt in range(max_retries):
        try:
            print(f"INFO: 正在加载模型 '{model_name}'... (尝试 {attempt + 1}/{max_retries})")

            # 设置自定义会话
            import sentence_transformers
            session = create_session_with_retries()

            model = SentenceTransformer(
                model_name,
                device='cpu'
            )
            print("INFO: 模型加载成功!")
            return model

        except Exception as e:
            print(f"尝试 {attempt + 1} 失败: {str(e)[:200]}...")
            if attempt < max_retries - 1:
                wait_time = 10 * (attempt + 1)
                print(f"等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
            else:
                raise e


def get_file_mtime(path: Path) -> float:
    """获取文件最后修改时间"""
    try:
        return path.stat().st_mtime
    except Exception:
        return 0.0


def main():
    print(f"--- 启动 FAISS 索引构建 (增量模式) ---")
    print(f"Obsidian Vault 路径: {VAULT_PATH}")
    print(f"FAISS 索引输出目录: {OUT_DIR}")
    print(f"Embedding 模型: {MODEL}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. 加载旧元数据和向量
    old_meta = {}
    old_vectors = None
    meta_path = OUT_DIR / "meta.json"
    if meta_path.exists():
        try:
            old_meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if VECTORS_PATH.exists():
                old_vectors = np.load(str(VECTORS_PATH))
                print(f"INFO: 已加载现有元数据，包含 {len(old_meta.get('items', []))} 个分块")
        except Exception as e:
            print(f"WARNING: 加载旧索引失败: {e}，将进行全量构建")

    # 建立 path -> {chunks_info} 映射
    file_cache = {}
    if old_meta and old_vectors is not None:
        current_idx = 0
        for item in old_meta.get("items", []):
            path = item["path"]
            if path not in file_cache:
                file_cache[path] = {"mtime": old_meta.get("file_mtimes", {}).get(path, 0), "chunks": []}
            
            # 保存 chunk 信息和对应的向量
            item_with_vec = item.copy()
            item_with_vec["vector"] = old_vectors[current_idx]
            file_cache[path]["chunks"].append(item_with_vec)
            current_idx += 1

    try:
        model = load_model_with_retry(MODEL)
    except Exception as e:
        print(f"ERROR: 加载模型失败: {e}")
        return

    new_items = []
    new_vecs = []
    file_mtimes = {}

    md_files = list(VAULT_PATH.rglob("*.md"))
    print(f"INFO: 扫描到 {len(md_files)} 个 Markdown 文件")

    for md in tqdm(md_files, desc="Processing files"):
        path_str = str(md)
        mtime = get_file_mtime(md)
        file_mtimes[path_str] = mtime

        # 检查是否可以使用缓存
        if path_str in file_cache and file_cache[path_str]["mtime"] == mtime:
            # 使用缓存
            for chunk in file_cache[path_str]["chunks"]:
                vec = chunk.pop("vector")
                new_items.append(chunk)
                new_vecs.append(vec)
            continue

        # 重新处理文件
        try:
            content = md.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            print(f"WARNING: 读取文件 '{md}' 失败: {e}")
            continue

        title = md.stem
        paras = [p.strip() for p in content.split("\n\n") if p.strip()]

        if not paras:
            continue

        # 编码新分块
        for i, p in enumerate(paras):
            chunk_data = {
                "path": path_str,
                "title": title,
                "chunk_id": i,
                "tags": [],
            }
            new_items.append(chunk_data)
            vec = model.encode(p, normalize_embeddings=True)
            new_vecs.append(vec.astype("float32"))

    if not new_vecs:
        print("WARNING: 没有发现任何笔记内容")
        return

    mat = np.vstack(new_vecs)
    dim = mat.shape[1]
    count = mat.shape[0]

    print(f"INFO: 最终索引包含 {count} 个向量，维度为 {dim}")
    print("INFO: 正在构建 FAISS 索引...")

    faiss_index = faiss.IndexFlatIP(dim)
    faiss_index.add(mat)

    # 保存文件
    faiss.write_index(faiss_index, str(OUT_DIR / "index.faiss"))
    np.save(str(VECTORS_PATH), mat)
    
    meta = {
        "dim": dim,
        "count": count,
        "items": new_items,
        "file_mtimes": file_mtimes,
        "model": MODEL,
        "indexed_time": datetime.now().isoformat()
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    
    print(f"\n✅ FAISS 索引同步成功！共 {count} 个分块。")


if __name__ == "__main__":
    main()
