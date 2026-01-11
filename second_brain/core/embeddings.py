"""
Embedding 后端模块

复用现有的 FAISS 检索能力，支持多种 Embedding 后端
"""

import os
from typing import List, Optional, Dict, Any
from pathlib import Path
from abc import ABC, abstractmethod


class EmbeddingBackend(ABC):
    """Embedding 后端基类"""
    
    def __init__(self, model: str):
        self.model = model
    
    @abstractmethod
    def embed(self, texts: List[str]) -> List[List[float]]:
        """将文本列表转换为向量列表"""
        pass
    
    def embed_single(self, text: str) -> List[float]:
        """嵌入单个文本"""
        return self.embed([text])[0]


class SentenceTransformerBackend(EmbeddingBackend):
    """SentenceTransformer 后端（本地模型）"""
    
    def __init__(self, model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        super().__init__(model)
        
        # 设置 HuggingFace 镜像
        os.environ.setdefault("HF_HUB_DISABLE_HEAD_REQUESTS", "1")
        os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
        
        from sentence_transformers import SentenceTransformer
        
        local_dir = os.environ.get("HF_LOCAL_MODEL_DIR")
        local_only = os.environ.get("HF_LOCAL_ONLY", "0") == "1"
        
        if local_dir and Path(local_dir).exists():
            self._model = SentenceTransformer(local_dir, cache_folder=local_dir)
        else:
            self._model = SentenceTransformer(
                model,
                cache_folder=os.environ.get("HF_CACHE_DIR"),
                local_files_only=local_only
            )
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        embeddings = self._model.encode(
            texts, 
            batch_size=64, 
            show_progress_bar=False, 
            normalize_embeddings=True
        )
        return [e.tolist() for e in embeddings]


class OpenAIEmbeddingBackend(EmbeddingBackend):
    """OpenAI Embedding 后端"""
    
    def __init__(
        self, 
        model: str = "text-embedding-3-small",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        super().__init__(model)
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL") or os.getenv("BASE_URL")
        
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not set for OpenAI embedding backend")
        
        from openai import OpenAI
        self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        result = []
        batch_size = 128
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            response = self._client.embeddings.create(model=self.model, input=batch)
            result.extend([d.embedding for d in response.data])
        
        return result


class OllamaEmbeddingBackend(EmbeddingBackend):
    """Ollama Embedding 后端（本地）"""
    
    def __init__(self, model: str = "nomic-embed-text", host: str = "http://localhost:11434"):
        super().__init__(model)
        self.host = host.rstrip("/")
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        import requests
        
        result = []
        url = f"{self.host}/api/embeddings"
        
        for text in texts:
            response = requests.post(url, json={"model": self.model, "prompt": text})
            response.raise_for_status()
            result.append(response.json()["embedding"])
        
        return result


def get_embedding_backend(
    backend: str = "st",
    model: Optional[str] = None
) -> EmbeddingBackend:
    """
    获取 Embedding 后端实例
    
    Args:
        backend: 后端类型 - "st" (SentenceTransformer), "openai", "ollama"
        model: 模型名称（可选，各后端有默认值）
    
    Returns:
        EmbeddingBackend 实例
    """
    backend = backend or os.getenv("EMBED_BACKEND", "st")
    
    if backend == "st":
        return SentenceTransformerBackend(
            model or os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        )
    elif backend == "openai":
        return OpenAIEmbeddingBackend(
            model or os.getenv("EMBED_MODEL", "text-embedding-3-small")
        )
    elif backend == "ollama":
        return OllamaEmbeddingBackend(
            model or os.getenv("EMBED_MODEL", "nomic-embed-text")
        )
    else:
        raise ValueError(f"Unknown embedding backend: {backend}")





