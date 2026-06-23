"""
Streamlit UI for RAG Agent.
Provides interactive web interface for document upload and Q&A.
"""

import os
import sys
import json
from pathlib import Path
from typing import Optional

import streamlit as st
import requests
from streamlit_chat import message

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.utils import setup_logging

logger = setup_logging()

# Streamlit page configuration
st.set_page_config(
    page_title="RAG Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Sidebar configuration
st.sidebar.title("RAG Agent Configuration")
api_url = st.sidebar.text_input(
    "API URL",
    value="http://localhost:8000",
    help="Base URL for the RAG Agent API"
)

st.sidebar.markdown("---")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "documents" not in st.session_state:
    st.session_state.documents = []


# Helper functions
def check_api_health(api_url: str) -> bool:
    """Check if API is healthy."""
    try:
        response = requests.get(f"{api_url}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def upload_document(api_url: str, file_path: str) -> dict:
    """Upload document to API."""
    try:
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(f"{api_url}/upload", files=files, timeout=30)
            response.raise_for_status()
            return response.json()
    except Exception as e:
        st.error(f"Upload failed: {str(e)}")
        return None


def ask_question(api_url: str, question: str, top_k: int = 5) -> dict:
    """Ask question to API."""
    try:
        payload = {
            "question": question,
            "top_k": top_k,
            "include_sources": True
        }
        response = requests.post(f"{api_url}/ask", json=payload, timeout=60)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Question failed: {str(e)}")
        return None


def get_api_status(api_url: str) -> dict:
    """Get API status."""
    try:
        response = requests.get(f"{api_url}/status", timeout=5)
        response.raise_for_status()
        return response.json()
    except:
        return None


# Main UI
st.title("🤖 RAG Agent")
st.markdown("### Retrieval-Augmented Generation System")

# Create tabs
tab1, tab2, tab3, tab4 = st.tabs(["Chat", "Upload", "System Status", "About"])

# Tab 1: Chat Interface
with tab1:
    st.subheader("💬 Chat Interface")
    
    # API health check
    if not check_api_health(api_url):
        st.warning(f"⚠️ API not available at {api_url}. Make sure the API is running.")
        st.markdown("""
        To start the API, run:
        ```bash
        cd api
        uvicorn main:app --reload --host 0.0.0.0 --port 8000
        ```
        """)
    else:
        st.success("✅ API is connected")
    
    # Chat container
    chat_container = st.container()
    
    # Input area
    st.markdown("---")
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        user_input = st.text_input(
            "Ask a question...",
            placeholder="Type your question here",
            key="user_input"
        )
    
    with col2:
        submit_button = st.button("Send", use_container_width=True, key="send_btn")
    
    # Process question
    if submit_button and user_input:
        if check_api_health(api_url):
            with st.spinner("Processing your question..."):
                result = ask_question(api_url, user_input)
                
                if result and result.get("status") == "success":
                    # Add to chat history
                    st.session_state.messages.append({
                        "role": "user",
                        "content": user_input
                    })
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": result["answer"],
                        "sources": result.get("sources", [])
                    })
                    st.rerun()
        else:
            st.error("API is not available")
    
    # Display chat history
    with chat_container:
        for i, msg in enumerate(st.session_state.messages):
            if msg["role"] == "user":
                with st.chat_message("user"):
                    st.write(msg["content"])
            else:
                with st.chat_message("assistant"):
                    st.write(msg["content"])
                    
                    # Display sources
                    if msg.get("sources"):
                        with st.expander("📚 Sources"):
                            for source in msg["sources"]:
                                st.markdown(f"""
                                **Source:** {source.get('metadata', {}).get('source', 'Unknown')}
                                
                                **Score:** {source.get('score', 0):.2f}
                                
                                {source.get('content', '')}
                                
                                ---
                                """)


# Tab 2: Document Upload
with tab2:
    st.subheader("📄 Upload Documents")
    
    uploaded_file = st.file_uploader(
        "Choose a file to upload (PDF or TXT)",
        type=["pdf", "txt", "md"],
        help="Upload PDF or text files for the RAG system"
    )
    
    if uploaded_file is not None:
        if st.button("Upload and Process", use_container_width=True):
            if check_api_health(api_url):
                with st.spinner(f"Uploading {uploaded_file.name}..."):
                    # Save temporary file
                    temp_path = f"/tmp/{uploaded_file.name}"
                    with open(temp_path, 'wb') as f:
                        f.write(uploaded_file.getbuffer())
                    
                    # Upload to API
                    result = upload_document(api_url, temp_path)
                    
                    if result and result.get("status") == "success":
                        st.success(f"✅ {uploaded_file.name} uploaded successfully!")
                        st.info("""
                        Document is being processed in the background:
                        1. Ingestion - cleaning and preprocessing
                        2. Chunking - splitting into smaller chunks
                        3. Embedding - creating vector embeddings
                        4. Indexing - storing in vector database
                        """)
                        
                        st.session_state.documents.append({
                            "filename": uploaded_file.name,
                            "type": result.get("source_type", "unknown"),
                            "status": "processing"
                        })
                    else:
                        st.error("Upload failed")
                        
                    # Clean up
                    os.remove(temp_path)
            else:
                st.error("API is not available")
    
    # Display uploaded documents
    if st.session_state.documents:
        st.markdown("### Uploaded Documents")
        for doc in st.session_state.documents:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"📄 **{doc['filename']}** ({doc['type']})")
            with col2:
                st.markdown(f"*{doc['status']}*")


# Tab 3: System Status
with tab3:
    st.subheader("🔧 System Status")
    
    if st.button("Refresh Status", use_container_width=True):
        status = get_api_status(api_url)
        
        if status:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "API Status",
                    "✅ Online",
                    "Connected"
                )
            
            with col2:
                vectorstore_stats = status.get("stats", {}).get("vectorstore", {})
                total_chunks = vectorstore_stats.get("total_chunks", 0)
                st.metric(
                    "Indexed Documents",
                    total_chunks,
                    "Chunks in database"
                )
            
            with col3:
                embedding_model = status.get("stats", {}).get("embedding_model", "Unknown")
                st.metric(
                    "Embedding Model",
                    embedding_model.split("/")[-1] if embedding_model else "Unknown",
                    "SentenceTransformers"
                )
            
            # Detailed stats
            st.markdown("### Detailed Statistics")
            st.json(status)
        else:
            st.error("Could not retrieve system status")
    
    # Admin actions
    st.markdown("---")
    st.markdown("### Admin Actions")
    
    if st.button("Clear Vector Store", help="Clear all indexed documents"):
        if st.confirm("Are you sure? This will clear all indexed documents."):
            try:
                response = requests.post(f"{api_url}/clear", timeout=10)
                if response.status_code == 200:
                    st.success("✅ Vector store cleared")
                else:
                    st.error("Failed to clear vector store")
            except Exception as e:
                st.error(f"Error: {str(e)}")


# Tab 4: About
with tab4:
    st.subheader("ℹ️ About RAG Agent")
    
    st.markdown("""
    ### Retrieval-Augmented Generation (RAG) System
    
    This is a production-ready RAG system that combines information retrieval with language generation
    to provide accurate, cited answers to user queries.
    
    #### Key Features:
    - 📄 **Multi-format ingestion**: PDF, Text, Markdown support
    - 🔍 **Semantic search**: Using SentenceTransformers embeddings
    - 💾 **Vector storage**: ChromaDB for efficient similarity search
    - 🤖 **Multiple LLM support**: Ollama, OpenAI, Anthropic, Groq
    - 📚 **Citation tracking**: Automatic source attribution
    - 🌐 **REST API**: FastAPI backend for easy integration
    - 💬 **Web UI**: Streamlit interface for interactive use
    
    #### Architecture:
    1. **Ingestion Pipeline**: Load and clean documents
    2. **Chunking Pipeline**: Split documents into semantic chunks
    3. **Embedding Pipeline**: Create vector embeddings
    4. **Retrieval Pipeline**: Find relevant chunks
    5. **Generation Pipeline**: Generate answers with context
    
    #### Technology Stack:
    - **Backend**: FastAPI, Python
    - **Frontend**: Streamlit
    - **Embeddings**: SentenceTransformers (all-MiniLM-L6-v2)
    - **Vector DB**: ChromaDB
    - **LLMs**: Local (Ollama) or Cloud (OpenAI, Anthropic, Groq)
    
    #### Documentation:
    - API Docs: http://localhost:8000/docs
    - Code: See repository
    
    #### Getting Started:
    1. Install dependencies: `pip install -r requirements.txt`
    2. Start API: `uvicorn api.main:app --reload`
    3. Start UI: `streamlit run ui/app.py`
    4. Upload documents and start asking questions!
    """)
    
    st.markdown("---")
    st.markdown("Built with ❤️ for AI-powered information retrieval")


# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center'>
    <small>RAG Agent v1.0.0 | Powered by LangChain, ChromaDB, and SentenceTransformers</small>
</div>
""", unsafe_allow_html=True)
