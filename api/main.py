"""
FastAPI backend for RAG Agent.
Provides REST API endpoints for document ingestion, Q&A, and system management.
"""

import os
import json
from pathlib import Path
from typing import Optional, List
import logging

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.utils import setup_logging, get_data_raw_dir, get_data_processed_dir, get_vectorstore_dir
from src.ingest import DocumentIngestionPipeline
from src.chunk import ChunkingPipeline
from src.embed import EmbeddingPipeline
from src.retrieve import RetrievalPipeline, RetrieverConfig
from src.generate import GenerationPipeline, LLMConfig

# Setup logging
logger = setup_logging(log_file="api.log")

# Initialize FastAPI app
app = FastAPI(
    title="RAG Agent API",
    description="REST API for Retrieval-Augmented Generation system",
    version="1.0.0"
)

# Initialize components
try:
    embedding_pipeline = EmbeddingPipeline(
        model_name="all-MiniLM-L6-v2",
        vectorstore_dir=str(get_vectorstore_dir())
    )
    logger.info("Embedding pipeline initialized")
except Exception as e:
    logger.error(f"Failed to initialize embedding pipeline: {str(e)}")
    embedding_pipeline = None

try:
    retrieval_pipeline = RetrievalPipeline(
        embedding_pipeline.embedding_model,
        embedding_pipeline.vectorstore,
        RetrieverConfig(top_k=5, enable_reranking=False)
    )
    logger.info("Retrieval pipeline initialized")
except Exception as e:
    logger.error(f"Failed to initialize retrieval pipeline: {str(e)}")
    retrieval_pipeline = None

try:
    generation_pipeline = GenerationPipeline(
        LLMConfig(api_provider="ollama", model="mistral")
    )
    logger.info("Generation pipeline initialized")
except Exception as e:
    logger.error(f"Failed to initialize generation pipeline: {str(e)}")
    generation_pipeline = None

# Request/Response models
class UploadResponse(BaseModel):
    """Response for document upload."""
    status: str
    message: str
    filename: str
    source_type: str

class QueryRequest(BaseModel):
    """Request for Q&A query."""
    question: str
    top_k: int = 5
    include_sources: bool = True

class QueryResponse(BaseModel):
    """Response for Q&A query."""
    question: str
    answer: str
    sources: List[dict] = []
    model: str
    status: str

class HealthResponse(BaseModel):
    """Response for health check."""
    status: str
    components: dict


# API Endpoints

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Health status of all components
    """
    components = {
        "embedding_pipeline": "ready" if embedding_pipeline else "unavailable",
        "retrieval_pipeline": "ready" if retrieval_pipeline else "unavailable",
        "generation_pipeline": "ready" if generation_pipeline else "unavailable"
    }
    
    status = "healthy" if all(v == "ready" for v in components.values()) else "degraded"
    
    logger.info(f"Health check: {status}")
    
    return HealthResponse(
        status=status,
        components=components
    )


@app.post("/upload")
async def upload_document(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
    """
    Upload and ingest a document (PDF or text).
    
    Args:
        file: Document file to upload
        
    Returns:
        Upload response with status
    """
    try:
        # Validate file type
        filename = file.filename.lower()
        if not (filename.endswith('.pdf') or filename.endswith('.txt') or filename.endswith('.md')):
            raise HTTPException(status_code=400, detail="Only PDF and text files are supported")
        
        # Save uploaded file
        raw_dir = get_data_raw_dir()
        filepath = raw_dir / file.filename
        
        content = await file.read()
        with open(filepath, 'wb') as f:
            f.write(content)
        
        logger.info(f"File uploaded: {filepath}")
        
        # Determine source type
        if filename.endswith('.pdf'):
            source_type = "pdf"
        else:
            source_type = "text"
        
        # Process in background
        if background_tasks:
            background_tasks.add_task(process_document, str(filepath), source_type)
        else:
            process_document(str(filepath), source_type)
        
        return UploadResponse(
            status="success",
            message="Document uploaded and queued for processing",
            filename=file.filename,
            source_type=source_type
        )
    
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def process_document(filepath: str, source_type: str):
    """
    Process uploaded document (background task).
    
    Args:
        filepath: Path to document
        source_type: Type of document (pdf, text, web)
    """
    try:
        logger.info(f"Processing document: {filepath}")
        
        # Ingest
        pipeline = DocumentIngestionPipeline()
        if source_type == "pdf":
            result = pipeline.ingest_pdf(filepath)
        else:
            result = pipeline.ingest_text(filepath)
        
        pipeline.save_ingestion_result(result)
        
        # Chunk
        chunking_pipeline = ChunkingPipeline()
        chunks = chunking_pipeline.chunk_ingestion_result(result)
        chunking_pipeline.save_chunks(chunks)
        
        # Embed
        if embedding_pipeline:
            embedding_pipeline.process_chunks(chunks)
        
        logger.info(f"Document processed: {len(chunks)} chunks created")
    
    except Exception as e:
        logger.error(f"Document processing failed: {str(e)}")


@app.post("/ask", response_model=QueryResponse)
async def ask_question(request: QueryRequest):
    """
    Ask a question and get an answer with sources.
    
    Args:
        request: Query request with question and parameters
        
    Returns:
        Answer with citations and sources
    """
    try:
        if not retrieval_pipeline:
            raise HTTPException(status_code=503, detail="Retrieval pipeline not available")
        
        if not generation_pipeline:
            raise HTTPException(status_code=503, detail="Generation pipeline not available")
        
        logger.info(f"Processing question: {request.question}")
        
        # Retrieve
        retrieval_result = retrieval_pipeline.retrieve(request.question)
        
        # Build context
        context = retrieval_pipeline.retriever.retriever.get_context_for_generation(
            request.question
        )
        
        # Generate
        generation_result = generation_pipeline.generate(request.question, context)
        
        # Extract sources if requested
        sources = []
        if request.include_sources and retrieval_result.get("documents"):
            for doc in retrieval_result["documents"][:3]:  # Top 3 sources
                sources.append({
                    "content": doc["content"][:200] + "...",
                    "metadata": doc["metadata"],
                    "score": doc["score"]
                })
        
        return QueryResponse(
            question=request.question,
            answer=generation_result["answer"],
            sources=sources,
            model=generation_result["model"],
            status=generation_result["status"]
        )
    
    except Exception as e:
        logger.error(f"Query processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status")
async def get_status():
    """
    Get system status including vector store information.
    
    Returns:
        System status
    """
    try:
        stats = {
            "vectorstore": embedding_pipeline.vectorstore.get_collection_stats() if embedding_pipeline else None,
            "embedding_model": embedding_pipeline.embedding_model.model_name if embedding_pipeline else None,
        }
        
        return JSONResponse({
            "status": "operational",
            "stats": stats
        })
    
    except Exception as e:
        logger.error(f"Status check failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clear")
async def clear_vectorstore():
    """
    Clear the vector store (admin endpoint).
    
    Returns:
        Confirmation message
    """
    try:
        if not embedding_pipeline:
            raise HTTPException(status_code=503, detail="Embedding pipeline not available")
        
        embedding_pipeline.vectorstore.clear()
        logger.info("Vector store cleared")
        
        return JSONResponse({
            "status": "success",
            "message": "Vector store cleared"
        })
    
    except Exception as e:
        logger.error(f"Clear vectorstore failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return JSONResponse({
        "name": "RAG Agent API",
        "version": "1.0.0",
        "endpoints": {
            "GET /health": "Health check",
            "POST /upload": "Upload document",
            "POST /ask": "Ask question",
            "GET /status": "Get system status",
            "POST /clear": "Clear vector store",
            "GET /docs": "API documentation"
        }
    })


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    # Run with: uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
