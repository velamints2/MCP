"""Core module - LLM and Embedding backends."""

from .llm import get_llm, LLMClient
from .embeddings import get_embedding_backend

__all__ = ["get_llm", "LLMClient", "get_embedding_backend"]





