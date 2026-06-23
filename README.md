# 🤖 RAG Agent - Production-Ready Retrieval-Augmented Generation System

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.31-red.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A **complete, production-ready** Retrieval-Augmented Generation (RAG) system that combines document retrieval with language generation to provide accurate, cited answers to user queries. Deploy locally or in the cloud with support for multiple LLM providers.

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Configuration](#configuration)
- [Deployment](#deployment)
- [Troubleshooting](#troubleshooting)

## 🎯 Overview

RAG Agent is a complete system for building AI applications that combine information retrieval with language generation. It improves upon pure generation models by grounding responses in actual data, ensuring accuracy and traceability.

### How It Works

```
User Query
    ↓
[Embedding] → Query embedding
    ↓
[Retrieval] → Search vector store
    ↓
[Retrieved Documents] → Relevant chunks with metadata
    ↓
[Context Injection] → Format context for LLM
    ↓
[Generation] → LLM generates answer with context
    ↓
[Citations] → Extract and format sources
    ↓
User Answer + Sources
```

## ✨ Features

### Core Capabilities
- **📄 Multi-format Document Ingestion**
  - PDF extraction with page numbers
  - Plain text files
  - Markdown documents
  - Web page scraping
  
- **🔍 Semantic Search**
  - SentenceTransformers embeddings (all-MiniLM-L6-v2)
  - Cosine similarity search
  - Top-k retrieval (configurable)
  - Optional result reranking
  
- **💾 Vector Storage**
  - ChromaDB for efficient storage
  - Persistent storage with auto-indexing
  - Metadata preservation
  - Collection management
  
- **🤖 Multiple LLM Support**
  - Local models (Ollama)
  - Cloud APIs (OpenAI, Anthropic, Groq)
  - Configurable parameters (temperature, top_p, max_tokens)
  - Fallback mechanisms
  
- **📚 Citation Tracking**
  - Automatic source attribution
  - Metadata-based citations
  - Multiple sources per answer
  - Relevance scoring

### System Features
- **🌐 REST API Backend** (FastAPI)
  - Document upload endpoint
  - Q&A endpoint
  - Health checks
  - System status
  - Admin operations
  
- **💬 Web UI** (Streamlit)
  - Interactive chat interface
  - Document upload form
  - System status dashboard
  - Configuration panel

- **🔧 Production-Ready Code**
  - Type hints throughout
  - Comprehensive logging
  - Error handling
  - Modular architecture
  - Docstrings for all functions

## 🏗️ Architecture

### System Components

```
┌─────────────────────────────────────────────────────────┐
│                    User Interface Layer                  │
│  ┌──────────────────────┬──────────────────────────────┐ │
│  │   Streamlit Web UI   │   FastAPI REST API          │ │
│  └──────────────────────┴──────────────────────────────┘ │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                    Pipeline Layer                        │
│  ┌────────────┬──────────┬────────┬─────────┬──────────┐ │
│  │  Ingestion │ Chunking │ Embed  │Retrieve │ Generate │ │
│  └────────────┴──────────┴────────┴─────────┴──────────┘ │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                    Storage Layer                         │
│  ┌──────────────┬──────────────────┬──────────────────┐ │
│  │ ChromaDB VDB │ Local Embeddings │ Document Files   │ │
│  └──────────────┴──────────────────┴──────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Ingestion**: Documents loaded, cleaned, and preprocessed
2. **Chunking**: Text split into semantic chunks with overlap
3. **Embedding**: Chunks converted to vector embeddings
4. **Storage**: Embeddings indexed in vector database
5. **Retrieval**: Similarity search on query embeddings
6. **Generation**: LLM generates answer using retrieved context
7. **Response**: Answer with citations returned to user

## 📁 Project Structure

```
rag-agent/
│
├── data/
│   ├── raw/                    # Original uploaded documents
│   └── processed/              # Cleaned and prepared documents
│
├── embeddings/                 # Embedding model cache
│
├── vectorstore/                # ChromaDB persistent storage
│
├── src/
│   ├── __init__.py
│   ├── utils.py               # Logging, path, file utilities
│   ├── ingest.py              # Document ingestion pipeline
│   ├── chunk.py               # Text chunking pipeline
│   ├── embed.py               # Embedding and vector store
│   ├── retrieve.py            # Retrieval pipeline
│   └── generate.py            # LLM generation pipeline
│
├── api/
│   └── main.py                # FastAPI backend
│
├── ui/
│   └── app.py                 # Streamlit frontend
│
├── requirements.txt           # Python dependencies
├── README.md                  # This file
└── .env                       # Environment variables (create this)
```

## 🚀 Installation

### Prerequisites

- Python 3.9+
- pip or conda
- 4GB+ RAM (8GB+ recommended)
- GPU optional but recommended

### Step 1: Clone or Create Project

```bash
cd /path/to/rag-agent
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Setup LLM (Choose One)

#### Option A: Use Ollama (Recommended for Local)

```bash
# Install Ollama from https://ollama.ai

# Download a model
ollama pull mistral
ollama pull llama2

# Run Ollama in background
ollama serve
```

#### Option B: Use OpenAI API

```bash
export OPENAI_API_KEY="your-api-key-here"
```

#### Option C: Use Anthropic Claude

```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

#### Option D: Use Groq API

```bash
export GROQ_API_KEY="your-api-key-here"
```

### Step 5: Create .env File

```bash
cat > .env << EOF
# LLM Configuration
LLM_PROVIDER=ollama  # Options: ollama, openai, anthropic, groq
LLM_MODEL=mistral
LLM_TEMPERATURE=0.7

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Embedding Configuration
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Optional API Keys
# OPENAI_API_KEY=sk-...
# ANTHROPIC_API_KEY=sk-ant-...
# GROQ_API_KEY=gsk-...
EOF
```

## 🏃 Quick Start

### 1. Start the API Server

```bash
cd api
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### 2. Start the Streamlit UI (in another terminal)

```bash
cd ui
streamlit run app.py
```

The UI will open at `http://localhost:8501`

### 3. Upload Documents

1. Go to the "Upload" tab
2. Select a PDF or text file
3. Click "Upload and Process"
4. Wait for processing to complete

### 4. Ask Questions

1. Go to the "Chat" tab
2. Type your question
3. Click "Send"
4. View the answer with sources

## 📚 Usage

### Via Streamlit UI

The UI provides:
- **Chat Tab**: Interactive Q&A interface
- **Upload Tab**: Document upload form
- **Status Tab**: System statistics and admin controls
- **About Tab**: Documentation and help

### Via API

#### Health Check

```bash
curl http://localhost:8000/health
```

#### Upload Document

```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@document.pdf"
```

#### Ask Question

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is RAG?",
    "top_k": 5,
    "include_sources": true
  }'
```

#### Get Status

```bash
curl http://localhost:8000/status
```

### Programmatic Usage

```python
from src.ingest import DocumentIngestionPipeline
from src.chunk import ChunkingPipeline
from src.embed import EmbeddingPipeline
from src.retrieve import RetrievalPipeline, RetrieverConfig
from src.generate import GenerationPipeline, LLMConfig

# 1. Ingest documents
ingest_pipeline = DocumentIngestionPipeline()
result = ingest_pipeline.ingest_pdf("document.pdf")
ingest_pipeline.save_ingestion_result(result)

# 2. Chunk documents
chunk_pipeline = ChunkingPipeline()
chunks = chunk_pipeline.chunk_ingestion_result(result)

# 3. Embed chunks
embed_pipeline = EmbeddingPipeline()
embed_pipeline.process_chunks(chunks)

# 4. Retrieve documents
retrieval_pipeline = RetrievalPipeline(
    embed_pipeline.embedding_model,
    embed_pipeline.vectorstore,
    RetrieverConfig(top_k=5)
)
retrieval_result = retrieval_pipeline.retrieve("Your question here")

# 5. Generate answer
gen_pipeline = GenerationPipeline(
    LLMConfig(api_provider="ollama", model="mistral")
)
answer = gen_pipeline.generate("Your question", context)
```

## 🔌 API Documentation

### Endpoints

#### GET /health
Health check endpoint
```json
{
  "status": "healthy",
  "components": {
    "embedding_pipeline": "ready",
    "retrieval_pipeline": "ready",
    "generation_pipeline": "ready"
  }
}
```

#### POST /upload
Upload and ingest a document
```bash
Request: multipart/form-data (file)
Response: {
  "status": "success",
  "message": "Document uploaded and queued for processing",
  "filename": "document.pdf",
  "source_type": "pdf"
}
```

#### POST /ask
Ask a question and get answer
```json
Request: {
  "question": "What is RAG?",
  "top_k": 5,
  "include_sources": true
}

Response: {
  "question": "What is RAG?",
  "answer": "RAG stands for Retrieval-Augmented Generation...",
  "sources": [
    {
      "content": "...",
      "metadata": {...},
      "score": 0.95
    }
  ],
  "model": "mistral",
  "status": "success"
}
```

#### GET /status
Get system status
```json
{
  "status": "operational",
  "stats": {
    "vectorstore": {
      "collection_name": "documents",
      "total_chunks": 150,
      "vectorstore_path": "..."
    },
    "embedding_model": "all-MiniLM-L6-v2"
  }
}
```

#### POST /clear
Clear vector store
```json
{
  "status": "success",
  "message": "Vector store cleared"
}
```

Full API documentation available at `http://localhost:8000/docs` (Swagger UI)

## ⚙️ Configuration

### Environment Variables

```
# LLM Provider
LLM_PROVIDER=ollama|openai|anthropic|groq
LLM_MODEL=model-name
LLM_TEMPERATURE=0.0-1.0
LLM_MAX_TOKENS=500-4000

# Embedding
EMBEDDING_MODEL=all-MiniLM-L6-v2

# API
API_HOST=0.0.0.0
API_PORT=8000

# Storage
VECTORSTORE_DIR=vectorstore
COLLECTION_NAME=documents

# Retrieval
TOP_K=5
MIN_SCORE=0.0
ENABLE_RERANKING=false

# Logging
LOG_LEVEL=INFO
```

### Code Configuration

All pipelines support runtime configuration:

```python
# Embedding Pipeline
EmbeddingPipeline(
    model_name="all-MiniLM-L6-v2",
    vectorstore_dir="vectorstore",
    collection_name="documents"
)

# Retrieval Pipeline
RetrieverConfig(
    top_k=5,
    min_score=0.0,
    enable_reranking=False,
    rerank_top_k=5
)

# Generation Pipeline
LLMConfig(
    api_provider="ollama",
    model="mistral",
    temperature=0.7,
    max_tokens=500,
    top_p=0.9
)

# Chunking Pipeline
ChunkingPipeline(
    chunk_size=500,
    overlap=100
)
```

## 🚢 Deployment

### Docker Deployment

```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000
EXPOSE 8501

CMD ["sh", "-c", "uvicorn api/main:app --host 0.0.0.0 --port 8000 & streamlit run ui/app.py"]
```

Build and run:
```bash
docker build -t rag-agent .
docker run -p 8000:8000 -p 8501:8501 rag-agent
```

### Production Considerations

1. **API Server**
   - Use production ASGI server: `gunicorn -w 4 -k uvicorn.workers.UvicornWorker api.main:app`
   - Enable HTTPS with reverse proxy (nginx)
   - Rate limiting
   - Authentication/Authorization
   - Load balancing

2. **Storage**
   - Use persistent volumes for vectorstore
   - Backup vector database regularly
   - Monitor disk space

3. **LLM Models**
   - Use dedicated GPU server for Ollama
   - Use API rate limits and quotas
   - Monitor API costs

4. **Monitoring**
   - Set up logging aggregation
   - Monitor API response times
   - Track embedding/retrieval performance
   - Alert on failures

## 🐛 Troubleshooting

### API Won't Start

```bash
# Check port is available
lsof -i :8000

# Check Python version
python --version  # Should be 3.9+

# Verify dependencies
pip list | grep -E "fastapi|pydantic|chromadb"
```

### Ollama Connection Error

```bash
# Make sure Ollama is running
ollama serve

# Check connection
curl http://localhost:11434/api/tags

# Try different model
ollama pull llama2
```

### Low Retrieval Quality

1. Increase chunk overlap: `ChunkingPipeline(overlap=200)`
2. Reduce chunk size: `ChunkingPipeline(chunk_size=300)`
3. Enable reranking: `RetrieverConfig(enable_reranking=True)`
4. Increase top_k: `RetrieverConfig(top_k=10)`

### Out of Memory

1. Reduce batch size
2. Use smaller embedding model
3. Increase available RAM
4. Use GPU if available

### No Results Returned

1. Check documents are uploaded: GET `/status`
2. Verify embeddings processed: Check `vectorstore/` directory
3. Try simpler query
4. Check logs for errors

## 📊 Performance Metrics

### Typical Performance (all-MiniLM-L6-v2 on CPU)

| Operation | Time | Notes |
|-----------|------|-------|
| Document Ingestion | 1-5s | Depends on file size |
| Text Chunking | <1s | Per 10k tokens |
| Embedding | 2-5s | Per 100 chunks |
| Retrieval | 0.1-0.5s | Vector similarity search |
| Generation | 5-30s | Depends on LLM model |
| **Total (Q&A)** | 10-40s | End-to-end latency |

### Optimization Tips

1. Use GPU-accelerated embeddings
2. Enable result caching
3. Batch process documents
4. Use smaller LLM models locally
5. Optimize chunk size (500-1000 chars)

## 📖 Example Use Cases

1. **Knowledge Base Q&A**: Answer questions about internal documentation
2. **Research Assistant**: Find relevant papers and summarize
3. **Customer Support**: Search FAQs and generate responses
4. **Legal Document Review**: Extract and summarize legal documents
5. **Medical Information**: Retrieve and summarize medical literature
6. **Code Documentation**: Understand codebases through queries

## 🤝 Contributing

To extend the system:

1. Add new document loaders in `src/ingest.py`
2. Implement alternative chunking strategies in `src/chunk.py`
3. Add new embedding models in `src/embed.py`
4. Implement advanced retrieval in `src/retrieve.py`
5. Add new LLM providers in `src/generate.py`

## 📝 License

MIT License - feel free to use for any purpose

## 🙏 Acknowledgments

Built with:
- [LangChain](https://www.langchain.com/) - LLM framework
- [ChromaDB](https://www.trychroma.com/) - Vector database
- [SentenceTransformers](https://www.sbert.net/) - Embeddings
- [FastAPI](https://fastapi.tiangolo.com/) - API framework
- [Streamlit](https://streamlit.io/) - Web UI framework

## 📧 Support

For issues and questions:
1. Check the Troubleshooting section
2. Review API documentation at `/docs`
3. Check logs in `api.log`
4. Review code comments and docstrings

---

**Happy retrieving and generating! 🚀**
