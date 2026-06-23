"""
Embedding and vector store pipeline for RAG Agent.
Uses SentenceTransformers for embeddings and ChromaDB for storage.
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import logging

import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:
    chromadb = None

from utils import save_json, load_json, logger as base_logger
from chunk import Chunk

logger = base_logger


class EmbeddingModel:
    """Wrapper for embedding models."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize embedding model.
        
        Args:
            model_name: Name of the SentenceTransformer model
        """
        if not SentenceTransformer:
            raise ImportError("sentence-transformers is required. Install with: pip install sentence-transformers")
        
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.model_name = model_name
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        
        logger.info(f"Model loaded. Embedding dimension: {self.embedding_dim}")
    
    def embed_text(self, text: str) -> np.ndarray:
        """
        Embed a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """
        Embed multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            Array of embedding vectors
        """
        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=True)
        logger.info(f"Embedded {len(texts)} texts")
        return embeddings
    
    def embed_chunks(self, chunks: List[Chunk]) -> Dict[str, np.ndarray]:
        """
        Embed chunks.
        
        Args:
            chunks: List of Chunk objects
            
        Returns:
            Dictionary mapping chunk_id to embedding
        """
        texts = [chunk.content for chunk in chunks]
        embeddings = self.embed_texts(texts)
        
        chunk_embeddings = {}
        for chunk, embedding in zip(chunks, embeddings):
            chunk_embeddings[chunk.chunk_id] = embedding
        
        return chunk_embeddings


class VectorStore:
    """Vector store management using ChromaDB."""
    
    def __init__(self, vectorstore_dir: str = "vectorstore", collection_name: str = "documents"):
        """
        Initialize vector store.
        
        Args:
            vectorstore_dir: Directory to store vector database
            collection_name: Name of the collection
        """
        if not chromadb:
            raise ImportError("chromadb is required. Install with: pip install chromadb")
        
        self.vectorstore_dir = Path(vectorstore_dir)
        self.vectorstore_dir.mkdir(parents=True, exist_ok=True)
        
        self.collection_name = collection_name
        
        # Initialize ChromaDB client
        settings = Settings(
            chroma_db_impl="duckdb+parquet",
            persist_directory=str(self.vectorstore_dir),
            anonymized_telemetry=False
        )
        
        self.client = chromadb.Client(settings)
        logger.info(f"Initialized ChromaDB client at {self.vectorstore_dir}")
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"Using collection: {collection_name}")
    
    def add_chunks(self, chunks: List[Chunk], embeddings: Dict[str, np.ndarray]) -> None:
        """
        Add chunks to vector store.
        
        Args:
            chunks: List of Chunk objects
            embeddings: Dictionary mapping chunk_id to embedding vector
        """
        ids = []
        documents = []
        metadatas = []
        embedding_list = []
        
        for chunk in chunks:
            if chunk.chunk_id not in embeddings:
                logger.warning(f"No embedding found for {chunk.chunk_id}")
                continue
            
            ids.append(chunk.chunk_id)
            documents.append(chunk.content)
            
            # Prepare metadata
            metadata = {
                "source": chunk.source,
                "chunk_index": chunk.chunk_index,
                "total_chunks": chunk.total_chunks,
            }
            
            if chunk.page_number is not None:
                metadata["page_number"] = chunk.page_number
            
            if chunk.metadata:
                metadata.update(chunk.metadata)
            
            metadatas.append(metadata)
            embedding_list.append(embeddings[chunk.chunk_id].tolist())
        
        if ids:
            self.collection.add(
                ids=ids,
                embeddings=embedding_list,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(f"Added {len(ids)} chunks to collection")
    
    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search vector store.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of top results to return
            
        Returns:
            List of search results with content and metadata
        """
        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=top_k
        )
        
        # Format results
        formatted_results = []
        
        if results['ids'] and len(results['ids']) > 0:
            for i, chunk_id in enumerate(results['ids'][0]):
                result = {
                    'chunk_id': chunk_id,
                    'content': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if results.get('distances') else None
                }
                formatted_results.append(result)
        
        return formatted_results
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get collection statistics.
        
        Returns:
            Collection statistics
        """
        count = self.collection.count()
        
        return {
            "collection_name": self.collection_name,
            "total_chunks": count,
            "vectorstore_path": str(self.vectorstore_dir)
        }
    
    def clear(self) -> None:
        """Clear the collection."""
        self.client.delete_collection(name=self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"Cleared collection: {self.collection_name}")


class EmbeddingPipeline:
    """Main embedding pipeline."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2",
                 vectorstore_dir: str = "vectorstore",
                 collection_name: str = "documents"):
        """
        Initialize embedding pipeline.
        
        Args:
            model_name: Embedding model name
            vectorstore_dir: Vector store directory
            collection_name: Collection name
        """
        self.embedding_model = EmbeddingModel(model_name)
        self.vectorstore = VectorStore(vectorstore_dir, collection_name)
        
        logger.info("Initialized EmbeddingPipeline")
    
    def process_chunks(self, chunks: List[Chunk]) -> None:
        """
        Process chunks: embed and store in vector store.
        
        Args:
            chunks: List of chunks to process
        """
        logger.info(f"Processing {len(chunks)} chunks")
        
        # Embed chunks
        embeddings = self.embedding_model.embed_chunks(chunks)
        
        # Add to vector store
        self.vectorstore.add_chunks(chunks, embeddings)
        
        # Log statistics
        stats = self.vectorstore.get_collection_stats()
        logger.info(f"Vector store stats: {stats}")
    
    def save_embeddings(self, chunks: List[Chunk], embeddings: Dict[str, np.ndarray],
                       output_file: str = "embeddings.json") -> str:
        """
        Save embeddings to file.
        
        Args:
            chunks: List of chunks
            embeddings: Dictionary mapping chunk_id to embedding
            output_file: Output file path
            
        Returns:
            Path to saved file
        """
        # Prepare data for serialization
        data = {
            "model": self.embedding_model.model_name,
            "embedding_dim": self.embedding_model.embedding_dim,
            "total_chunks": len(chunks),
            "embeddings": {}
        }
        
        for chunk_id, embedding in embeddings.items():
            data["embeddings"][chunk_id] = embedding.tolist()
        
        # Save
        with open(output_file, 'w') as f:
            json.dump(data, f)
        
        logger.info(f"Saved embeddings to {output_file}")
        return output_file
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get pipeline statistics.
        
        Returns:
            Statistics dictionary
        """
        return {
            "embedding_model": self.embedding_model.model_name,
            "embedding_dim": self.embedding_model.embedding_dim,
            "vectorstore": self.vectorstore.get_collection_stats()
        }


# Example usage
if __name__ == "__main__":
    from chunk import ChunkingPipeline
    
    # Create sample chunks
    pipeline = ChunkingPipeline()
    sample_result = {
        "source": "sample.txt",
        "source_type": "text",
        "cleaned_text": """The RAG system combines retrieval and generation. 
        Retrieval means finding relevant documents. 
        Generation means creating new text based on those documents.""",
        "metadata": {}
    }
    
    chunks = pipeline.chunk_ingestion_result(sample_result)
    
    # Create embedding pipeline
    embedding_pipeline = EmbeddingPipeline(
        vectorstore_dir="vectorstore",
        collection_name="documents"
    )
    
    # Process chunks
    embedding_pipeline.process_chunks(chunks)
    
    # Print stats
    stats = embedding_pipeline.get_stats()
    print(f"Stats: {json.dumps(stats, indent=2)}")
