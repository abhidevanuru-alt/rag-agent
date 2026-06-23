"""
Text chunking pipeline for RAG Agent.
Implements recursive character text splitting with metadata preservation.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import logging

from utils import save_json, load_json, logger as base_logger

logger = base_logger


@dataclass
class Chunk:
    """Represents a text chunk with metadata."""
    content: str
    chunk_id: str
    source: str
    page_number: Optional[int] = None
    chunk_index: int = 0
    total_chunks: int = 1
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary."""
        data = asdict(self)
        if self.metadata is None:
            data['metadata'] = {}
        return data


class RecursiveCharacterTextSplitter:
    """
    Recursively split text into chunks with specified size and overlap.
    """
    
    def __init__(self, chunk_size: int = 500, overlap: int = 100, 
                 separators: Optional[List[str]] = None):
        """
        Initialize text splitter.
        
        Args:
            chunk_size: Target chunk size in characters
            overlap: Overlap between chunks in characters
            separators: List of separators to use for splitting (in order of preference)
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
        
        # Default separators: paragraph, sentence, word, character
        self.separators = separators or ["\n\n", "\n", ". ", " ", ""]
        
        if overlap >= chunk_size:
            raise ValueError("Overlap must be less than chunk_size")
        
        logger.info(f"Initialized RecursiveCharacterTextSplitter: "
                   f"chunk_size={chunk_size}, overlap={overlap}")
    
    def split_text(self, text: str) -> List[str]:
        """
        Split text into chunks.
        
        Args:
            text: Text to split
            
        Returns:
            List of text chunks
        """
        chunks = []
        separator = self.separators[-1]
        
        for i, sep in enumerate(self.separators):
            if sep == "":
                separator = sep
                break
            
            if sep in text:
                separator = sep
                break
        
        # Now split by separator
        if separator:
            splits = text.split(separator)
        else:
            splits = list(text)
        
        # Filter empty splits
        good_splits = []
        for s in splits:
            if len(s) > 10:  # Minimum chunk size
                good_splits.append(s)
        
        # Merge chunks with overlap
        return self._merge_splits(good_splits, separator)
    
    def _merge_splits(self, splits: List[str], separator: str) -> List[str]:
        """
        Merge splits back together to meet chunk size.
        
        Args:
            splits: List of text splits
            separator: Separator used for splitting
            
        Returns:
            List of merged chunks
        """
        step = self.chunk_size - self.overlap
        chunks = []
        current_chunk = ""
        
        for split in splits:
            # Calculate new length with separator
            add_len = len(split) + len(separator)
            
            if len(current_chunk) + add_len <= self.chunk_size:
                # Add to current chunk
                if current_chunk:
                    current_chunk += separator + split
                else:
                    current_chunk = split
            else:
                # Save current chunk and start new one
                if current_chunk:
                    chunks.append(current_chunk)
                
                # Calculate overlap for new chunk
                while len(split) > self.chunk_size:
                    chunks.append(split[:self.chunk_size])
                    split = split[self.chunk_size - self.overlap:]
                
                current_chunk = split
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks
    
    def split_documents(self, documents: List[Dict[str, Any]]) -> List[Chunk]:
        """
        Split multiple documents into chunks.
        
        Args:
            documents: List of documents with 'content' and optional metadata
            
        Returns:
            List of Chunk objects
        """
        chunks = []
        chunk_counter = 0
        
        for doc in documents:
            content = doc.get('content', '')
            source = doc.get('source', 'unknown')
            page_number = doc.get('page_number')
            doc_metadata = doc.get('metadata', {})
            
            # Split text
            text_chunks = self.split_text(content)
            total_chunks = len(text_chunks)
            
            for i, chunk_content in enumerate(text_chunks):
                chunk = Chunk(
                    content=chunk_content,
                    chunk_id=f"chunk_{chunk_counter}",
                    source=source,
                    page_number=page_number,
                    chunk_index=i,
                    total_chunks=total_chunks,
                    metadata=doc_metadata
                )
                chunks.append(chunk)
                chunk_counter += 1
                
                logger.debug(f"Created {chunk.chunk_id} from {source}")
        
        logger.info(f"Split {len(documents)} documents into {len(chunks)} chunks")
        return chunks


class ChunkingPipeline:
    """Main chunking pipeline for documents."""
    
    def __init__(self, chunk_size: int = 500, overlap: int = 100,
                 processed_dir: Optional[str] = None):
        """
        Initialize chunking pipeline.
        
        Args:
            chunk_size: Target chunk size in characters
            overlap: Overlap between chunks
            processed_dir: Directory containing processed documents
        """
        self.splitter = RecursiveCharacterTextSplitter(chunk_size, overlap)
        self.processed_dir = Path(processed_dir or "data/processed")
        
        logger.info(f"Initialized ChunkingPipeline")
    
    def chunk_ingestion_result(self, ingestion_result: Dict[str, Any]) -> List[Chunk]:
        """
        Chunk a single ingestion result.
        
        Args:
            ingestion_result: Result from ingestion pipeline
            
        Returns:
            List of chunks
        """
        document = {
            'content': ingestion_result['cleaned_text'],
            'source': ingestion_result['source'],
            'source_type': ingestion_result['source_type'],
            'page_number': ingestion_result.get('page_count'),
            'metadata': ingestion_result.get('metadata', {})
        }
        
        chunks = self.splitter.split_documents([document])
        logger.info(f"Chunked {document['source']} into {len(chunks)} chunks")
        return chunks
    
    def chunk_from_file(self, filepath: str) -> List[Chunk]:
        """
        Load ingestion result from file and chunk it.
        
        Args:
            filepath: Path to ingestion result JSON file
            
        Returns:
            List of chunks
        """
        try:
            result = load_json(filepath)
            chunks = self.chunk_ingestion_result(result)
            return chunks
        except Exception as e:
            logger.error(f"Error chunking file {filepath}: {str(e)}")
            raise
    
    def save_chunks(self, chunks: List[Chunk], output_filename: Optional[str] = None) -> str:
        """
        Save chunks to JSON file.
        
        Args:
            chunks: List of chunks to save
            output_filename: Optional output filename
            
        Returns:
            Path to saved file
        """
        if not output_filename:
            output_filename = "chunks.json"
        
        filepath = self.processed_dir / output_filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert chunks to dictionaries
        chunk_dicts = [chunk.to_dict() for chunk in chunks]
        
        save_json({
            'total_chunks': len(chunks),
            'chunks': chunk_dicts
        }, str(filepath))
        
        logger.info(f"Saved {len(chunks)} chunks to {filepath}")
        return str(filepath)
    
    def load_chunks(self, filepath: str) -> List[Chunk]:
        """
        Load chunks from JSON file.
        
        Args:
            filepath: Path to chunks JSON file
            
        Returns:
            List of Chunk objects
        """
        try:
            data = load_json(filepath)
            chunks = []
            
            for chunk_dict in data.get('chunks', []):
                chunk = Chunk(**chunk_dict)
                chunks.append(chunk)
            
            logger.info(f"Loaded {len(chunks)} chunks from {filepath}")
            return chunks
        except Exception as e:
            logger.error(f"Error loading chunks from {filepath}: {str(e)}")
            raise
    
    def batch_chunk(self, ingestion_results: List[Dict[str, Any]], 
                   output_filename: str = "chunks.json") -> List[Chunk]:
        """
        Batch chunk multiple ingestion results.
        
        Args:
            ingestion_results: List of ingestion results
            output_filename: Output filename for all chunks
            
        Returns:
            Combined list of all chunks
        """
        all_chunks = []
        
        for result in ingestion_results:
            try:
                chunks = self.chunk_ingestion_result(result)
                all_chunks.extend(chunks)
            except Exception as e:
                logger.error(f"Error processing {result.get('source')}: {str(e)}")
                continue
        
        if all_chunks:
            self.save_chunks(all_chunks, output_filename)
        
        logger.info(f"Batch chunking complete: {len(all_chunks)} total chunks")
        return all_chunks


# Example usage
if __name__ == "__main__":
    pipeline = ChunkingPipeline(chunk_size=500, overlap=100)
    
    # Example ingestion result
    sample_result = {
        "source": "sample.txt",
        "source_type": "text",
        "cleaned_text": """The Retrieval-Augmented Generation (RAG) system is an advanced approach to building AI applications
that combine retrieval and generation. It works by first retrieving relevant documents from a knowledge
base and then using them to generate accurate responses. This approach is more reliable than pure
generation models as it grounds responses in actual data. RAG systems typically consist of several components:
a retriever, a ranker, and a generator. The retriever finds relevant documents, the ranker scores them,
and the generator produces the final answer using the retrieved context.""",
        "metadata": {"type": "documentation"}
    }
    
    chunks = pipeline.chunk_ingestion_result(sample_result)
    pipeline.save_chunks(chunks)
    
    for chunk in chunks:
        print(f"\n{chunk.chunk_id}:")
        print(f"Content: {chunk.content[:100]}...")
