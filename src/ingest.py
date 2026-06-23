"""
Document ingestion pipeline for RAG Agent.
Handles PDF, text, and web page loading with cleaning and preprocessing.
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict, Any, List
import logging

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

import requests
from datetime import datetime

from utils import (
    setup_logging, get_data_raw_dir, get_data_processed_dir,
    save_text, save_json, clean_text, logger as base_logger
)

logger = base_logger


class DocumentIngestionPipeline:
    """Main ingestion pipeline for documents."""
    
    def __init__(self, raw_dir: Optional[str] = None, processed_dir: Optional[str] = None):
        """
        Initialize ingestion pipeline.
        
        Args:
            raw_dir: Directory to store raw documents
            processed_dir: Directory to store processed documents
        """
        self.raw_dir = Path(raw_dir or get_data_raw_dir())
        self.processed_dir = Path(processed_dir or get_data_processed_dir())
        
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initialized DocumentIngestionPipeline")
        logger.info(f"Raw directory: {self.raw_dir}")
        logger.info(f"Processed directory: {self.processed_dir}")
    
    def ingest_pdf(self, pdf_path: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Ingest PDF file and extract text.
        
        Args:
            pdf_path: Path to PDF file
            metadata: Optional metadata to attach
            
        Returns:
            Ingestion result with text and metadata
        """
        if not PdfReader:
            raise ImportError("pypdf is required for PDF ingestion. Install with: pip install pypdf")
        
        logger.info(f"Ingesting PDF: {pdf_path}")
        
        try:
            reader = PdfReader(pdf_path)
            text = ""
            page_count = len(reader.pages)
            
            for page_num, page in enumerate(reader.pages):
                text += f"\n--- Page {page_num + 1} ---\n"
                text += page.extract_text()
            
            # Clean text
            cleaned_text = clean_text(text)
            
            # Create result
            result = {
                "source": pdf_path,
                "source_type": "pdf",
                "page_count": page_count,
                "raw_text": text,
                "cleaned_text": cleaned_text,
                "ingestion_date": datetime.now().isoformat(),
                "metadata": metadata or {}
            }
            
            logger.info(f"Successfully ingested PDF: {pdf_path} ({page_count} pages)")
            return result
            
        except Exception as e:
            logger.error(f"Error ingesting PDF {pdf_path}: {str(e)}")
            raise
    
    def ingest_text(self, text_path: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Ingest plain text file.
        
        Args:
            text_path: Path to text file
            metadata: Optional metadata to attach
            
        Returns:
            Ingestion result with text and metadata
        """
        logger.info(f"Ingesting text file: {text_path}")
        
        try:
            with open(text_path, 'r', encoding='utf-8') as f:
                raw_text = f.read()
            
            # Clean text
            cleaned_text = clean_text(raw_text)
            
            # Create result
            result = {
                "source": text_path,
                "source_type": "text",
                "raw_text": raw_text,
                "cleaned_text": cleaned_text,
                "ingestion_date": datetime.now().isoformat(),
                "metadata": metadata or {}
            }
            
            logger.info(f"Successfully ingested text file: {text_path}")
            return result
            
        except Exception as e:
            logger.error(f"Error ingesting text file {text_path}: {str(e)}")
            raise
    
    def ingest_web(self, url: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Ingest web page from URL.
        
        Args:
            url: URL of web page
            metadata: Optional metadata to attach
            
        Returns:
            Ingestion result with text and metadata
        """
        if not BeautifulSoup:
            raise ImportError("beautifulsoup4 is required for web ingestion. Install with: pip install beautifulsoup4")
        
        logger.info(f"Ingesting web page: {url}")
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style tags
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text(separator='\n')
            
            # Clean text
            cleaned_text = clean_text(text)
            
            # Create result
            result = {
                "source": url,
                "source_type": "web",
                "raw_text": text,
                "cleaned_text": cleaned_text,
                "ingestion_date": datetime.now().isoformat(),
                "metadata": metadata or {"url": url}
            }
            
            logger.info(f"Successfully ingested web page: {url}")
            return result
            
        except Exception as e:
            logger.error(f"Error ingesting web page {url}: {str(e)}")
            raise
    
    def ingest_text_string(self, text: str, source: str = "direct_input", 
                          metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Ingest text provided as string.
        
        Args:
            text: Text content
            source: Source identifier
            metadata: Optional metadata to attach
            
        Returns:
            Ingestion result with text and metadata
        """
        logger.info(f"Ingesting text string from: {source}")
        
        try:
            # Clean text
            cleaned_text = clean_text(text)
            
            # Create result
            result = {
                "source": source,
                "source_type": "string",
                "raw_text": text,
                "cleaned_text": cleaned_text,
                "ingestion_date": datetime.now().isoformat(),
                "metadata": metadata or {}
            }
            
            logger.info(f"Successfully ingested text string from {source}")
            return result
            
        except Exception as e:
            logger.error(f"Error ingesting text string from {source}: {str(e)}")
            raise
    
    def save_ingestion_result(self, result: Dict[str, Any], filename: Optional[str] = None) -> str:
        """
        Save ingestion result to file.
        
        Args:
            result: Ingestion result to save
            filename: Optional filename (auto-generated if not provided)
            
        Returns:
            Path to saved file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            source_name = Path(result["source"]).stem
            filename = f"{source_name}_{timestamp}.json"
        
        filepath = self.processed_dir / filename
        
        # Save processed text separately
        text_filename = filepath.stem + ".txt"
        text_filepath = self.processed_dir / text_filename
        
        save_text(result["cleaned_text"], str(text_filepath))
        
        # Save metadata
        metadata_result = {
            "source": result["source"],
            "source_type": result["source_type"],
            "ingestion_date": result["ingestion_date"],
            "metadata": result["metadata"],
            "text_file": text_filename,
            "page_count": result.get("page_count")
        }
        
        save_json(metadata_result, str(filepath))
        logger.info(f"Saved ingestion result to {filepath}")
        
        return str(filepath)
    
    def batch_ingest(self, file_paths: List[str], source_types: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Batch ingest multiple files.
        
        Args:
            file_paths: List of file paths to ingest
            source_types: List of source types (pdf, text, etc.) - auto-detected if not provided
            
        Returns:
            List of ingestion results
        """
        results = []
        
        for i, file_path in enumerate(file_paths):
            try:
                # Auto-detect source type if not provided
                if source_types:
                    source_type = source_types[i]
                else:
                    ext = Path(file_path).suffix.lower()
                    if ext == '.pdf':
                        source_type = 'pdf'
                    elif ext in ['.txt', '.md']:
                        source_type = 'text'
                    else:
                        logger.warning(f"Unknown file type for {file_path}, skipping")
                        continue
                
                # Ingest based on type
                if source_type == 'pdf':
                    result = self.ingest_pdf(file_path)
                elif source_type == 'text':
                    result = self.ingest_text(file_path)
                else:
                    logger.warning(f"Unsupported source type: {source_type}")
                    continue
                
                # Save result
                self.save_ingestion_result(result)
                results.append(result)
                
            except Exception as e:
                logger.error(f"Failed to ingest {file_path}: {str(e)}")
                continue
        
        logger.info(f"Batch ingestion complete: {len(results)}/{len(file_paths)} files processed")
        return results


# Example usage
if __name__ == "__main__":
    pipeline = DocumentIngestionPipeline()
    
    # Example: Ingest text string
    sample_text = """
    The Retrieval-Augmented Generation (RAG) system is an advanced approach to building AI applications
    that combine retrieval and generation. It works by first retrieving relevant documents from a knowledge
    base and then using them to generate accurate responses. This approach is more reliable than pure
    generation models as it grounds responses in actual data.
    """
    
    result = pipeline.ingest_text_string(sample_text, source="sample_document")
    filepath = pipeline.save_ingestion_result(result, "sample.json")
    print(f"Ingestion complete: {filepath}")
