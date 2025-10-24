from fastapi import APIRouter, File, UploadFile, HTTPException
from models.schemas import PDFUploadResponse
from services.ocr_service import perform_ocr
from services.extract_service import summarize_and_qa
from services.embedding_service import embed_and_index

router = APIRouter()

@router.post("/upload_pdf", response_model=PDFUploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload PDF → OCR → Extraction (nobda/résumé/questions) → Indexation FAISS
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Fichier PDF uniquement")
    
    try:
        # Étape 1: OCR
        print(f"OCR de {file.filename}...")
        doc_id, ocr_text = perform_ocr(file)
        
        # Étape 2: Extraction metadata
        print(f"Extraction pour {doc_id}...")
        metadata = summarize_and_qa(doc_id, ocr_text)
        
        # Étape 3: Embeddings + FAISS
        print(f"Indexation pour {doc_id}...")
        embed_and_index(doc_id, ocr_text)
        
        return PDFUploadResponse(**metadata)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")