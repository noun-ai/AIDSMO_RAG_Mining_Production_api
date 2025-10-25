from pathlib import Path
from dotenv import load_dotenv  # ADD THIS

# Load .env file
load_dotenv()  # ADD THIS
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from endpoints.upload_pdf import router as upload_router
from endpoints.chat import router as chat_router
import os
from pathlib import Path

# Créer dossiers nécessaires
Path("data").mkdir(exist_ok=True)
Path("utils").mkdir(exist_ok=True)  # AJOUTÉ

app = FastAPI(
    title="RAG API - Bibliothèque Numérique Maroc",
    description="API RAG avec OCR arabe/anglais + extraction nobda/résumé/questions",
    version="1.0.0"
)

# CORS pour Laravel
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router, prefix="/api", tags=["Upload PDF"])
app.include_router(chat_router, prefix="/api", tags=["Chat RAG"])

@app.get("/")

def root():
    return {
        "status": "running",
        "features": [
            "Auto-detect OCR mode (force_full_page_ocr)",
            "Document type-specific questions (6 types)",
            "Arabic/English OCR with Tesseract",
            "FAISS indexing + RAG chat"
        ],
        "endpoints": {
            "upload": "/api/upload_pdf",
            "document_types": "/api/document_types",
            "chat": "/api/chat",
            "docs": "/docs"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)