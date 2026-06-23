"""
Configuration module for RAG Agent.
Loads settings from environment variables and configuration files.
"""

import os
from typing import Optional
from pathlib import Path


class Config:
    """Main configuration class."""
    
    # Project paths
    PROJECT_ROOT = Path(__file__).parent.parent
    DATA_DIR = PROJECT_ROOT / "data"
    RAW_DATA_DIR = DATA_DIR / "raw"
    PROCESSED_DATA_DIR = DATA_DIR / "processed"
    VECTORSTORE_DIR = PROJECT_ROOT / "vectorstore"
    EMBEDDINGS_DIR = PROJECT_ROOT / "embeddings"
    
    # LLM Configuration
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
    LLM_MODEL = os.getenv("LLM_MODEL", "mistral")
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "500"))
    LLM_TOP_P = float(os.getenv("LLM_TOP_P", "0.9"))
    
    # Embedding Configuration
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    
    # API Configuration
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    API_WORKERS = int(os.getenv("API_WORKERS", "4"))
    
    # Vectorstore Configuration
    COLLECTION_NAME = os.getenv("COLLECTION_NAME", "documents")
    
    # Retrieval Configuration
    RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))
    RETRIEVAL_MIN_SCORE = float(os.getenv("RETRIEVAL_MIN_SCORE", "0.0"))
    ENABLE_RERANKING = os.getenv("ENABLE_RERANKING", "false").lower() == "true"
    RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "5"))
    
    # Chunking Configuration
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))
    
    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "api.log")
    
    # Ollama Configuration
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    
    # API Keys (optional)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    
    @classmethod
    def validate(cls) -> bool:
        """
        Validate configuration.
        
        Returns:
            True if configuration is valid
        """
        # Create required directories
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)
        cls.EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Validate values
        if not 0 <= cls.LLM_TEMPERATURE <= 1:
            raise ValueError("LLM_TEMPERATURE must be between 0 and 1")
        
        if cls.CHUNK_SIZE <= 0:
            raise ValueError("CHUNK_SIZE must be positive")
        
        if cls.CHUNK_OVERLAP >= cls.CHUNK_SIZE:
            raise ValueError("CHUNK_OVERLAP must be less than CHUNK_SIZE")
        
        if cls.RETRIEVAL_TOP_K <= 0:
            raise ValueError("RETRIEVAL_TOP_K must be positive")
        
        return True
    
    @classmethod
    def to_dict(cls) -> dict:
        """
        Convert configuration to dictionary.
        
        Returns:
            Configuration as dictionary
        """
        return {
            "llm": {
                "provider": cls.LLM_PROVIDER,
                "model": cls.LLM_MODEL,
                "temperature": cls.LLM_TEMPERATURE,
                "max_tokens": cls.LLM_MAX_TOKENS,
                "top_p": cls.LLM_TOP_P,
            },
            "embedding": {
                "model": cls.EMBEDDING_MODEL,
            },
            "api": {
                "host": cls.API_HOST,
                "port": cls.API_PORT,
                "workers": cls.API_WORKERS,
            },
            "retrieval": {
                "top_k": cls.RETRIEVAL_TOP_K,
                "min_score": cls.RETRIEVAL_MIN_SCORE,
                "enable_reranking": cls.ENABLE_RERANKING,
                "rerank_top_k": cls.RERANK_TOP_K,
            },
            "chunking": {
                "chunk_size": cls.CHUNK_SIZE,
                "overlap": cls.CHUNK_OVERLAP,
            },
            "logging": {
                "level": cls.LOG_LEVEL,
                "file": cls.LOG_FILE,
            },
            "paths": {
                "project_root": str(cls.PROJECT_ROOT),
                "data": str(cls.DATA_DIR),
                "vectorstore": str(cls.VECTORSTORE_DIR),
                "embeddings": str(cls.EMBEDDINGS_DIR),
            }
        }


# Create default instance
config = Config()

# Validate on import
try:
    config.validate()
except Exception as e:
    print(f"Configuration validation error: {str(e)}")
