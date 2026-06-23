"""
Utility functions for RAG Agent system.
Includes logging, path management, and helper functions.
"""

import logging
import os
from pathlib import Path
from typing import Optional
import json

# Configure logging
def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None) -> logging.Logger:
    """
    Setup logging configuration for the RAG system.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path to save logs
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, log_level))
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level))
    
    # Formatter
    formatter = logging.Formatter(
        '[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    
    # Remove existing handlers
    logger.handlers.clear()
    logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, log_level))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

# Get logger
logger = setup_logging()


# Path management
def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent


def ensure_dir_exists(dir_path: str) -> Path:
    """
    Ensure directory exists, create if it doesn't.
    
    Args:
        dir_path: Path to directory
        
    Returns:
        Path object
    """
    path = Path(dir_path)
    path.mkdir(parents=True, exist_ok=True)
    logger.debug(f"Directory ensured: {path}")
    return path


def get_data_raw_dir() -> Path:
    """Get raw data directory."""
    return ensure_dir_exists(os.path.join(get_project_root(), "data", "raw"))


def get_data_processed_dir() -> Path:
    """Get processed data directory."""
    return ensure_dir_exists(os.path.join(get_project_root(), "data", "processed"))


def get_embeddings_dir() -> Path:
    """Get embeddings directory."""
    return ensure_dir_exists(os.path.join(get_project_root(), "embeddings"))


def get_vectorstore_dir() -> Path:
    """Get vectorstore directory."""
    return ensure_dir_exists(os.path.join(get_project_root(), "vectorstore"))


# File I/O helpers
def save_json(data: dict, filepath: str) -> None:
    """
    Save data to JSON file.
    
    Args:
        data: Data to save
        filepath: Path to save file
    """
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved JSON to {filepath}")


def load_json(filepath: str) -> dict:
    """
    Load data from JSON file.
    
    Args:
        filepath: Path to JSON file
        
    Returns:
        Loaded data
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    logger.info(f"Loaded JSON from {filepath}")
    return data


def save_text(text: str, filepath: str) -> None:
    """
    Save text to file.
    
    Args:
        text: Text to save
        filepath: Path to save file
    """
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    logger.info(f"Saved text to {filepath}")


def load_text(filepath: str) -> str:
    """
    Load text from file.
    
    Args:
        filepath: Path to text file
        
    Returns:
        Loaded text
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()
    logger.info(f"Loaded text from {filepath}")
    return text


# Text processing helpers
def clean_text(text: str) -> str:
    """
    Clean text by removing extra whitespace and special characters.
    
    Args:
        text: Text to clean
        
    Returns:
        Cleaned text
    """
    # Remove multiple spaces
    text = ' '.join(text.split())
    
    # Remove common headers/footers patterns
    lines = text.split('\n')
    lines = [line.strip() for line in lines if line.strip() and len(line.strip()) > 3]
    
    return '\n'.join(lines)


def chunk_text_simple(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """
    Simple text chunking without using tokenizers.
    
    Args:
        text: Text to chunk
        chunk_size: Size of each chunk in characters
        overlap: Overlap between chunks in characters
        
    Returns:
        List of text chunks
    """
    chunks = []
    step = chunk_size - overlap
    
    for i in range(0, len(text), step):
        chunk = text[i:i + chunk_size]
        if chunk.strip():
            chunks.append(chunk)
    
    return chunks


def truncate_text(text: str, max_length: int = 1000) -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        
    Returns:
        Truncated text
    """
    if len(text) > max_length:
        return text[:max_length] + "..."
    return text
