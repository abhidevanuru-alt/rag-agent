#!/usr/bin/env python3
"""
Example script demonstrating RAG Agent usage.
Run this script to test the complete RAG pipeline.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from ingest import DocumentIngestionPipeline
from chunk import ChunkingPipeline
from embed import EmbeddingPipeline
from retrieve import RetrievalPipeline, RetrieverConfig
from generate import GenerationPipeline, LLMConfig
from utils import setup_logging

# Setup logging
logger = setup_logging(log_level="INFO")


def main():
    """Main example function."""
    
    print("\n" + "="*60)
    print("RAG Agent - Complete Pipeline Example")
    print("="*60 + "\n")
    
    # Step 1: Create sample document
    print("📝 Step 1: Creating sample document...")
    sample_text = """
    Retrieval-Augmented Generation (RAG) is a powerful approach in AI that combines 
    information retrieval with text generation. The key idea is to retrieve relevant 
    documents from a knowledge base first, then use those documents to generate 
    accurate and cited answers.
    
    RAG systems work in three main steps:
    1. Retrieval: Find relevant documents matching the query
    2. Context Assembly: Combine retrieved documents into context
    3. Generation: Generate answer using the context
    
    Benefits of RAG:
    - Improved accuracy through grounding in real data
    - Reduced hallucinations
    - Easy to update with new information
    - Transparent source attribution
    - Lower computational requirements than pure generation
    
    Applications include customer support, knowledge bases, research assistance,
    and many other domains where accuracy and citations are important.
    """
    
    # Step 2: Ingest document
    print("📥 Step 2: Ingesting document...")
    ingest_pipeline = DocumentIngestionPipeline()
    ingestion_result = ingest_pipeline.ingest_text_string(
        sample_text,
        source="example_document",
        metadata={"type": "tutorial"}
    )
    print(f"   ✓ Document ingested: {len(ingestion_result['cleaned_text'])} characters")
    
    # Step 3: Chunk document
    print("\n✂️  Step 3: Chunking document...")
    chunking_pipeline = ChunkingPipeline(chunk_size=300, overlap=50)
    chunks = chunking_pipeline.chunk_ingestion_result(ingestion_result)
    print(f"   ✓ Created {len(chunks)} chunks")
    for i, chunk in enumerate(chunks[:2]):
        print(f"      Chunk {i+1}: {chunk.content[:80]}...")
    
    # Step 4: Create embeddings
    print("\n🔢 Step 4: Creating embeddings...")
    print("   (This may take a moment as it downloads the embedding model...)")
    try:
        embedding_pipeline = EmbeddingPipeline(
            model_name="all-MiniLM-L6-v2",
            vectorstore_dir="vectorstore_example",
            collection_name="example_docs"
        )
        embedding_pipeline.process_chunks(chunks)
        print(f"   ✓ Embedded {len(chunks)} chunks")
        
        # Step 5: Retrieve documents
        print("\n🔍 Step 5: Retrieving relevant documents...")
        retrieval_pipeline = RetrievalPipeline(
            embedding_pipeline.embedding_model,
            embedding_pipeline.vectorstore,
            RetrieverConfig(top_k=3)
        )
        
        test_queries = [
            "What is RAG?",
            "How does retrieval augmented generation work?",
            "What are the benefits of RAG?"
        ]
        
        for query in test_queries:
            print(f"\n   Query: '{query}'")
            retrieval_result = retrieval_pipeline.retrieve(query)
            
            for doc in retrieval_result["documents"]:
                print(f"   ├─ [{doc['chunk_id']}] Score: {doc['score']:.2f}")
                print(f"   │  {doc['content'][:60]}...")
        
        # Step 6: Generate answers
        print("\n\n🤖 Step 6: Generating answers...")
        print("   (Make sure Ollama is running: ollama serve)")
        print("   (Or configure a different LLM provider in the code)\n")
        
        try:
            generation_pipeline = GenerationPipeline(
                LLMConfig(api_provider="ollama", model="mistral", max_tokens=200)
            )
            
            for query in test_queries[:1]:  # Just do first query to save time
                print(f"   Query: {query}")
                
                # Get context
                context = retrieval_pipeline.retriever.retriever.get_context_for_generation(query)
                
                # Generate answer
                print("   Generating answer...")
                result = generation_pipeline.generate(query, context)
                
                if result["status"] == "success":
                    print(f"   Answer: {result['answer']}\n")
                else:
                    print(f"   Error: {result['answer']}\n")
        
        except Exception as e:
            print(f"   ⚠️  Skipping generation step: {str(e)}")
            print("   Make sure Ollama is running and configured correctly")
    
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        print("   Make sure you have internet connection for downloading models")
        return
    
    # Summary
    print("\n" + "="*60)
    print("✅ Example completed successfully!")
    print("="*60)
    print("\nWhat was demonstrated:")
    print("  1. Document ingestion and cleaning")
    print("  2. Text chunking with overlap")
    print("  3. Embedding generation with SentenceTransformers")
    print("  4. Vector storage and retrieval")
    print("  5. LLM-based answer generation")
    print("\nNext steps:")
    print("  1. Start the API: uvicorn api.main:app --reload")
    print("  2. Start the UI: streamlit run ui/app.py")
    print("  3. Upload your own documents and start asking questions!")


if __name__ == "__main__":
    main()
