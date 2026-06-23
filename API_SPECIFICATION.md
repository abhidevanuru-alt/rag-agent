# RAG Agent API Specification

## Overview

RESTful API for the RAG Agent system. All endpoints return JSON responses.

## Base URL

```
http://localhost:8000
```

## API Documentation

Interactive API documentation is available at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## Authentication

Currently, the API does not require authentication. In production, add authentication middleware.

## Response Format

All successful responses follow this format:

```json
{
  "status": "success",
  "data": {},
  "message": "Optional message"
}
```

Error responses:

```json
{
  "status": "error",
  "message": "Error description",
  "detail": "Detailed error information"
}
```

## Rate Limiting

Not currently implemented. Add in production using middleware.

## Endpoints

### 1. Health Check

**Endpoint**: `GET /health`

**Description**: Check API health and component status

**Response**: 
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

**Status Codes**:
- `200`: All systems operational
- `503`: One or more components unavailable

---

### 2. System Status

**Endpoint**: `GET /status`

**Description**: Get detailed system statistics

**Response**:
```json
{
  "status": "operational",
  "stats": {
    "vectorstore": {
      "collection_name": "documents",
      "total_chunks": 150,
      "vectorstore_path": "/path/to/vectorstore"
    },
    "embedding_model": "all-MiniLM-L6-v2"
  }
}
```

**Status Codes**:
- `200`: Success
- `500`: Error retrieving status

---

### 3. Upload Document

**Endpoint**: `POST /upload`

**Description**: Upload and ingest a document

**Request**:
```
Content-Type: multipart/form-data

Parameters:
- file (required): Document file (PDF, TXT, MD)
```

**Example**:
```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@document.pdf"
```

**Response**:
```json
{
  "status": "success",
  "message": "Document uploaded and queued for processing",
  "filename": "document.pdf",
  "source_type": "pdf"
}
```

**Status Codes**:
- `200`: Upload successful
- `400`: Invalid file type
- `500`: Upload failed

**Supported File Types**:
- `.pdf` - PDF documents
- `.txt` - Plain text
- `.md` - Markdown

---

### 4. Ask Question

**Endpoint**: `POST /ask`

**Description**: Ask a question and get an answer with sources

**Request**:
```json
{
  "question": "What is RAG?",
  "top_k": 5,
  "include_sources": true
}
```

**Request Body Parameters**:
- `question` (required): User's question (string)
- `top_k` (optional): Number of top results (integer, default: 5)
- `include_sources` (optional): Include source documents (boolean, default: true)

**Example**:
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is RAG?",
    "top_k": 5,
    "include_sources": true
  }'
```

**Response**:
```json
{
  "question": "What is RAG?",
  "answer": "Retrieval-Augmented Generation (RAG) is an approach that combines information retrieval with text generation...",
  "sources": [
    {
      "content": "RAG systems combine retrieval and generation capabilities...",
      "metadata": {
        "source": "document.pdf",
        "page_number": 1,
        "chunk_index": 0
      },
      "score": 0.95
    }
  ],
  "model": "mistral",
  "status": "success"
}
```

**Status Codes**:
- `200`: Question processed successfully
- `503`: Pipelines not available
- `500`: Processing error

**Response Fields**:
- `question`: The question that was asked
- `answer`: Generated answer (string)
- `sources`: List of retrieved source documents
  - `content`: Excerpt from the document
  - `metadata`: Document metadata (source, page, chunk info)
  - `score`: Similarity score (0-1)
- `model`: LLM model used
- `status`: Processing status (success/error)

---

### 5. Clear Vector Store

**Endpoint**: `POST /clear`

**Description**: Clear all indexed documents from vector store (Admin)

**Example**:
```bash
curl -X POST "http://localhost:8000/clear"
```

**Response**:
```json
{
  "status": "success",
  "message": "Vector store cleared"
}
```

**Status Codes**:
- `200`: Successfully cleared
- `503`: Vectorstore not available
- `500`: Clear failed

---

### 6. Root Information

**Endpoint**: `GET /`

**Description**: Get API information and available endpoints

**Response**:
```json
{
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
}
```

---

## Error Handling

### Common Error Responses

**400 Bad Request**
```json
{
  "detail": "Only PDF and text files are supported"
}
```

**503 Service Unavailable**
```json
{
  "detail": "Retrieval pipeline not available"
}
```

**500 Internal Server Error**
```json
{
  "detail": "Internal server error"
}
```

### Error Codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 400 | Bad Request |
| 404 | Not Found |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

---

## Usage Examples

### Python Requests

```python
import requests
import json

API_URL = "http://localhost:8000"

# 1. Health check
response = requests.get(f"{API_URL}/health")
print(response.json())

# 2. Upload document
files = {'file': open('document.pdf', 'rb')}
response = requests.post(f"{API_URL}/upload", files=files)
print(response.json())

# 3. Ask question
payload = {
    "question": "What is RAG?",
    "top_k": 5,
    "include_sources": True
}
response = requests.post(f"{API_URL}/ask", json=payload)
result = response.json()
print(f"Answer: {result['answer']}")
print(f"Sources: {result['sources']}")
```

### JavaScript/Node.js

```javascript
const API_URL = "http://localhost:8000";

// Ask a question
async function askQuestion(question) {
  const response = await fetch(`${API_URL}/ask`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question: question,
      top_k: 5,
      include_sources: true
    })
  });
  
  const data = await response.json();
  return data;
}

// Usage
askQuestion("What is RAG?").then(result => {
  console.log("Answer:", result.answer);
  console.log("Sources:", result.sources);
});
```

### cURL

```bash
# Health check
curl http://localhost:8000/health

# Upload document
curl -X POST http://localhost:8000/upload \
  -F "file=@document.pdf"

# Ask question
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is RAG?",
    "top_k": 5,
    "include_sources": true
  }'

# Get status
curl http://localhost:8000/status

# Clear vector store
curl -X POST http://localhost:8000/clear
```

---

## Configuration

### Environment Variables

```bash
# LLM Configuration
LLM_PROVIDER=ollama
LLM_MODEL=mistral
LLM_TEMPERATURE=0.7

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Retrieval Configuration
RETRIEVAL_TOP_K=5
```

---

## Performance

### Typical Response Times

| Operation | Time |
|-----------|------|
| Health check | <100ms |
| Status check | <500ms |
| Document upload | 1-10s |
| Question answering | 10-60s |

### Optimization Tips

1. Use smaller `top_k` for faster retrieval
2. Batch questions together
3. Use GPU for embeddings if available
4. Cache frequently asked questions

---

## Deployment

### Gunicorn (Production)

```bash
gunicorn -w 4 -k uvicorn.workers.UvicornWorker api.main:app
```

### Docker

```bash
docker-compose up -d
```

### Kubernetes

See `k8s/` directory for Kubernetes manifests.

---

## Rate Limiting (Future)

Consider implementing rate limiting in production:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/ask")
@limiter.limit("30/minute")
async def ask_question(request: QueryRequest):
    ...
```

---

## Security Considerations

1. **Authentication**: Add API key authentication
2. **CORS**: Configure CORS properly for frontend
3. **Input Validation**: Sanitize file uploads
4. **Rate Limiting**: Prevent abuse
5. **Logging**: Monitor API usage
6. **SSL/TLS**: Use HTTPS in production

---

## Support

- API Docs: http://localhost:8000/docs
- Issues: Check logs and README
- Configuration: See .env.example
