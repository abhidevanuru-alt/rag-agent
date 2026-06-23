"""
Retrieval pipeline for RAG Agent.
Implements similarity search with optional reranking.
"""

from typing import List, Dict, Any, Optional
import logging

from embed import EmbeddingModel, VectorStore
from utils import logger as base_logger

logger = base_logger


class RetrieverConfig:
    """Configuration for retriever."""
    
    def __init__(self, top_k: int = 5, min_score: float = 0.0,
                 enable_reranking: bool = False, rerank_top_k: Optional[int] = None):
        """
        Initialize retriever config.
        
        Args:
            top_k: Number of top results to return
            min_score: Minimum similarity score
            enable_reranking: Whether to enable reranking
            rerank_top_k: Number of results to keep after reranking
        """
        self.top_k = top_k
        self.min_score = min_score
        self.enable_reranking = enable_reranking
        self.rerank_top_k = rerank_top_k or top_k


class Retriever:
    """Retriever for finding relevant documents."""
    
    def __init__(self, embedding_model: EmbeddingModel, vectorstore: VectorStore,
                 config: Optional[RetrieverConfig] = None):
        """
        Initialize retriever.
        
        Args:
            embedding_model: Embedding model instance
            vectorstore: Vector store instance
            config: Retriever configuration
        """
        self.embedding_model = embedding_model
        self.vectorstore = vectorstore
        self.config = config or RetrieverConfig()
        
        logger.info(f"Initialized Retriever with config: top_k={self.config.top_k}, "
                   f"enable_reranking={self.config.enable_reranking}")
    
    def retrieve(self, query: str) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents for a query.
        
        Args:
            query: Query string
            
        Returns:
            List of relevant documents with metadata and scores
        """
        logger.info(f"Retrieving documents for query: {query[:100]}...")
        
        # Embed query
        query_embedding = self.embedding_model.embed_text(query)
        
        # Search vector store
        results = self.vectorstore.search(query_embedding, top_k=self.config.top_k)
        
        # Filter by minimum score
        filtered_results = []
        for result in results:
            distance = result.get('distance', 0)
            
            # Convert distance to similarity (cosine distance to similarity)
            # Distance in [0, 2] for cosine, similarity = 1 - distance/2
            similarity = 1 - (distance / 2) if distance is not None else 0.5
            
            if similarity >= self.config.min_score:
                result['similarity_score'] = similarity
                filtered_results.append(result)
        
        logger.info(f"Retrieved {len(filtered_results)} documents")
        
        return filtered_results
    
    def retrieve_by_embedding(self, query_embedding: List[float]) -> List[Dict[str, Any]]:
        """
        Retrieve using pre-computed embedding.
        
        Args:
            query_embedding: Query embedding vector
            
        Returns:
            List of relevant documents
        """
        import numpy as np
        
        query_embedding_np = np.array(query_embedding)
        results = self.vectorstore.search(query_embedding_np, top_k=self.config.top_k)
        
        logger.info(f"Retrieved {len(results)} documents by embedding")
        return results
    
    def rerank_results(self, query: str, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Rerank results using cross-encoder (simple implementation: similarity-based).
        
        Args:
            query: Query string
            results: Retrieved results
            
        Returns:
            Reranked results
        """
        if not self.config.enable_reranking or not results:
            return results
        
        logger.info(f"Reranking {len(results)} results")
        
        # Simple reranking: already sorted by similarity from vector store
        # In a production system, you might use a cross-encoder model here
        
        reranked = sorted(
            results,
            key=lambda x: x.get('similarity_score', 0),
            reverse=True
        )
        
        # Keep only top_k after reranking
        reranked = reranked[:self.config.rerank_top_k]
        
        logger.info(f"After reranking: {len(reranked)} results")
        return reranked


class RetrievalPipeline:
    """Main retrieval pipeline."""
    
    def __init__(self, embedding_model: EmbeddingModel, vectorstore: VectorStore,
                 config: Optional[RetrieverConfig] = None):
        """
        Initialize retrieval pipeline.
        
        Args:
            embedding_model: Embedding model
            vectorstore: Vector store
            config: Retriever configuration
        """
        self.retriever = Retriever(embedding_model, vectorstore, config)
        logger.info("Initialized RetrievalPipeline")
    
    def retrieve(self, query: str) -> Dict[str, Any]:
        """
        Full retrieval pipeline.
        
        Args:
            query: Query string
            
        Returns:
            Retrieval result with documents and metadata
        """
        # Retrieve documents
        results = self.retriever.retrieve(query)
        
        # Optional reranking
        if self.retriever.config.enable_reranking:
            results = self.retriever.rerank_results(query, results)
        
        # Format result
        retrieval_result = {
            "query": query,
            "total_results": len(results),
            "documents": []
        }
        
        for i, result in enumerate(results):
            doc = {
                "rank": i + 1,
                "chunk_id": result["chunk_id"],
                "content": result["content"],
                "score": result.get("similarity_score", 0),
                "metadata": result.get("metadata", {})
            }
            retrieval_result["documents"].append(doc)
        
        logger.info(f"Retrieval complete: {len(results)} documents")
        return retrieval_result
    
    def retrieve_with_context(self, query: str, context_window: int = 2) -> Dict[str, Any]:
        """
        Retrieve documents with context from neighboring chunks.
        
        Args:
            query: Query string
            context_window: Number of neighboring chunks to include
            
        Returns:
            Retrieval result with context
        """
        result = self.retrieve(query)
        
        # Note: In a full implementation, you would retrieve neighboring chunks
        # This is simplified for now
        
        return result
    
    def get_context_for_generation(self, query: str, max_tokens: int = 2000) -> str:
        """
        Get context string for LLM generation.
        
        Args:
            query: Query string
            max_tokens: Maximum tokens to include
            
        Returns:
            Context string formatted for LLM
        """
        result = self.retrieve(query)
        
        context_parts = []
        token_count = 0
        
        for doc in result["documents"]:
            # Rough token estimation: 1 word ≈ 1.3 tokens
            doc_tokens = int(len(doc["content"].split()) * 1.3)
            
            if token_count + doc_tokens > max_tokens:
                break
            
            # Add source information
            source = doc["metadata"].get("source", "Unknown")
            score = doc["score"]
            
            context_part = f"""
[Source: {source} (Score: {score:.2f})]
{doc["content"]}
---"""
            
            context_parts.append(context_part)
            token_count += doc_tokens
        
        context = "\n".join(context_parts)
        logger.info(f"Generated context with approximately {token_count} tokens")
        
        return context


# Example usage
if __name__ == "__main__":
    from embed import EmbeddingPipeline
    from chunk import ChunkingPipeline, Chunk
    
    # Initialize models
    embedding_model = EmbeddingModel("all-MiniLM-L6-v2")
    vectorstore = VectorStore("vectorstore", "documents")
    
    # Create retrieval pipeline
    config = RetrieverConfig(top_k=5, enable_reranking=False)
    retrieval_pipeline = RetrievalPipeline(embedding_model, vectorstore, config)
    
    # Example: retrieve documents
    query = "How does RAG work?"
    result = retrieval_pipeline.retrieve(query)
    
    print(f"Query: {result['query']}")
    print(f"Found {result['total_results']} documents")
    
    for doc in result["documents"]:
        print(f"\nRank {doc['rank']}: {doc['chunk_id']} (Score: {doc['score']:.2f})")
        print(f"Content: {doc['content'][:100]}...")
