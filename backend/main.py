"""
FastAPI Main Application
Personal Document Intelligence System for DSA Notes
"""

import os
import tempfile
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import logging
from core.ingest import DSANotesIngestor
from core.engine import DSAChatEngine

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Ajay's DSA Notes Intelligence",
    description="Personal Document Intelligence System for Data Structures and Algorithms Notes",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class ChatRequest(BaseModel):
    question: str
    top_k: Optional[int] = 5

class ChatResponse(BaseModel):
    status: str
    answer: str
    metadata: Dict[str, Any]
    suggestions: Optional[List[str]] = []

class UploadResponse(BaseModel):
    status: str
    message: str
    file_info: Dict[str, Any]

# Global variables for our engines
ingestor: Optional[DSANotesIngestor] = None
chat_engine: Optional[DSAChatEngine] = None

def get_required_env_var(var_name: str) -> str:
    """Get required environment variable or raise error"""
    value = os.getenv(var_name)
    if not value:
        raise ValueError(f"Missing required environment variable: {var_name}")
    return value

def initialize_engines():
    """Initialize the ingestion and chat engines"""
    global ingestor, chat_engine
    
    try:
        # Get required environment variables
        google_api_key = get_required_env_var("GOOGLE_API_KEY")
        pinecone_api_key = get_required_env_var("PINECONE_API_KEY")
        pinecone_environment = get_required_env_var("PINECONE_ENVIRONMENT")
        index_name = os.getenv("PINECONE_INDEX_NAME", "ajay-dsa-notes")
        
        # Initialize engines
        ingestor = DSANotesIngestor(
            pinecone_api_key=pinecone_api_key,
            pinecone_environment=pinecone_environment,
            google_api_key=google_api_key,
            index_name=index_name
        )
        
        chat_engine = DSAChatEngine(
            pinecone_api_key=pinecone_api_key,
            pinecone_environment=pinecone_environment,
            google_api_key=google_api_key,
            index_name=index_name
        )
        
        logger.info("Successfully initialized all engines")
        
    except Exception as e:
        logger.error(f"Failed to initialize engines: {e}")
        raise

def get_ingestor():
    """Dependency to get ingestor instance"""
    if ingestor is None:
        raise HTTPException(status_code=500, detail="Ingestor not initialized")
    return ingestor

def get_chat_engine():
    """Dependency to get chat engine instance"""
    if chat_engine is None:
        raise HTTPException(status_code=500, detail="Chat engine not initialized")
    return chat_engine

@app.on_event("startup")
async def startup_event():
    """Initialize engines on startup"""
    try:
        initialize_engines()
        logger.info("Application startup completed successfully")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to Ajay's DSA Notes Intelligence System",
        "version": "1.0.0",
        "status": "active",
        "endpoints": {
            "/upload": "POST - Upload DSA notes PDF",
            "/chat": "POST - Chat with your DSA notes",
            "/health": "GET - Health check"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check if engines are initialized
        engines_status = {
            "ingestor": ingestor is not None,
            "chat_engine": chat_engine is not None
        }
        
        # Check environment variables
        env_vars_status = {
            "google_api_key": bool(os.getenv("GOOGLE_API_KEY")),
            "pinecone_api_key": bool(os.getenv("PINECONE_API_KEY")),
            "pinecone_environment": bool(os.getenv("PINECONE_ENVIRONMENT"))
        }
        
        return {
            "status": "healthy",
            "engines": engines_status,
            "environment": env_vars_status,
            "all_systems": all(engines_status.values()) and all(env_vars_status.values())
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }

@app.post("/upload", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    ingestor: DSANotesIngestor = Depends(get_ingestor)
):
    """
    Upload and process a DSA notes PDF
    """
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            raise HTTPException(
                status_code=400, 
                detail="Only PDF files are supported"
            )
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
            # Write uploaded file to temporary file
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Process the PDF
            logger.info(f"Processing uploaded file: {file.filename}")
            
            result = ingestor.ingest_pdf(
                pdf_path=temp_file_path,
                doc_metadata={
                    'original_filename': file.filename,
                    'file_size': len(content),
                    'upload_type': 'api_upload'
                }
            )
            
            if result['status'] == 'success':
                return UploadResponse(
                    status="success",
                    message=f"Successfully processed {file.filename}",
                    file_info={
                        'filename': file.filename,
                        'size_bytes': len(content),
                        'chunks_created': result['chunks_created'],
                        'vectors_stored': result['vectors_stored']
                    }
                )
            else:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to process PDF: {result.get('error', 'Unknown error')}"
                )
                
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file_path)
            except Exception as cleanup_error:
                logger.warning(f"Failed to clean up temp file: {cleanup_error}")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload processing error: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/chat", response_model=ChatResponse)
async def chat_with_notes(
    request: ChatRequest,
    chat_engine: DSAChatEngine = Depends(get_chat_engine)
):
    """
    Chat with your DSA notes using RAG
    """
    try:
        logger.info(f"Processing chat request: {request.question[:50]}...")
        
        # Validate input
        if not request.question.strip():
            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty"
            )
        
        # Get response from chat engine
        result = chat_engine.chat(
            question=request.question,
            top_k=min(request.top_k, 10)  # Limit to max 10 chunks
        )
        
        if result['status'] == 'error':
            raise HTTPException(
                status_code=500,
                detail=result.get('error', 'Chat processing failed')
            )
        
        # Generate suggestions based on retrieved context
        suggestions = chat_engine.get_chat_suggestions(
            result.get('retrieved_chunks', [])
        )
        
        return ChatResponse(
            status=result['status'],
            answer=result['answer'],
            metadata=result['metadata'],
            suggestions=suggestions
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat processing error: {e}")
        raise HTTPException(
            status_code=500, 
            detail=f"Chat failed: {str(e)}"
        )

@app.get("/stats")
async def get_system_stats():
    """Get system statistics"""
    try:
        return {
            "message": "Statistics endpoint - would show index stats, document count, etc.",
            "note": "Implement using Pinecone index.describe_index_stats() for detailed metrics"
        }
    except Exception as e:
        logger.error(f"Stats retrieval error: {e}")
        return {"error": str(e)}

# Error handlers
@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    return {"error": f"Configuration error: {str(exc)}", "status_code": 500}

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return {"error": "Internal server error", "status_code": 500}

if __name__ == "__main__":
    import uvicorn
    
    # Get host and port from environment
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    
    print(f"🚀 Starting Ajay's DSA Notes Intelligence System")
    print(f"📖 Make sure to:")
    print(f"   1. Copy .env.template to .env")
    print(f"   2. Fill in your API keys")
    print(f"   3. Install dependencies: pip install -r requirements.txt")
    print(f"🌐 Server will be available at: http://{host}:{port}")
    
    uvicorn.run(app, host=host, port=port)