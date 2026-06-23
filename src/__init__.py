"""
RAG Agent - Retrieval-Augmented Generation System
A production-ready system for building AI applications with retrieval and generation.
"""

__version__ = "1.0.0"
__author__ = "RAG Agent Team"
__description__ = "Production-ready Retrieval-Augmented Generation System"

from .utils import setup_logging, get_project_root
from .ingest import DocumentIngestionPipeline
from .chunk import ChunkingPipeline, RecursiveCharacterTextSplitter
from .embed import EmbeddingPipeline, EmbeddingModel, VectorStore
from .retrieve import RetrievalPipeline, Retriever, RetrieverConfig
from .generate import GenerationPipeline, Generator, LLMConfig

__all__ = [
    "setup_logging",
    "get_project_root",
    "DocumentIngestionPipeline",
    "ChunkingPipeline",
    "RecursiveCharacterTextSplitter",
    "EmbeddingPipeline",
    "EmbeddingModel",
    "VectorStore",
    "RetrievalPipeline",
    "Retriever",
    "RetrieverConfig",
    "GenerationPipeline",
    "Generator",
    "LLMConfig",
]
