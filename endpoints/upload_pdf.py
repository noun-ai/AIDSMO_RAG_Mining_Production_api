from fastapi import APIRouter, File, UploadFile, Form, HTTPException
from enum import Enum
from services.ocr_service import perform_ocr
from services.extract_service import summarize_and_qa
from services.embedding_service import embed_and_index

router = APIRouter()

class DocumentType(str, Enum):
    """Types de documents disponibles"""
    studies = "studies"
    national_reports = "national_reports"
    scientific_papers = "scientific_papers"
    scientific_materials = "scientific_materials"
    magazines = "magazines"
    mining_laws = "mining_laws"

DOC_TYPE_LABELS = {
    "studies": "الدراسات",
    "national_reports": "التقارير الوطنية",
    "scientific_papers": "الأوراق والأبحاث العلمية",
    "scientific_materials": "المواد العلمية",
    "magazines": "المجلات",
    "mining_laws": "القوانين والتشريعات"
}

DOC_TYPE_QUESTIONS_COUNT = {
    "studies": 6,
    "national_reports": 6,
    "scientific_papers": 3,
    "scientific_materials": 3,
    "magazines": 3,
    "mining_laws": 3
}

@router.post("/upload_pdf")
async def upload_pdf(
    file: UploadFile = File(..., description="Fichier PDF à traiter"),
    doc_type: DocumentType = Form(
        ...,
        description=(
            "نوع الوثيقة | Document Type:\n\n"
            "• studies → الدراسات (6 أسئلة)\n"
            "• national_reports → التقارير الوطنية (6 أسئلة)\n"
            "• scientific_papers → الأوراق والأبحاث العلمية (3 أسئلة)\n"
            "• scientific_materials → المواد العلمية (3 أسئلة)\n"
            "• magazines → المجلات (3 أسئلة)\n"
            "• mining_laws → القوانين والتشريعات (3 أسئلة)"
        ),
        title="نوع الوثيقة"
    )
):
    """
    Upload PDF avec OCR automatique et extraction selon le type de document
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Le fichier doit être au format PDF")
    
    try:
        doc_type_label = DOC_TYPE_LABELS.get(doc_type.value, doc_type.value)
        num_questions = DOC_TYPE_QUESTIONS_COUNT.get(doc_type.value, 3)
        
        print(f"\n{'='*70}")
        print(f"📄 Traitement: {file.filename}")
        print(f"📋 Type: {doc_type_label} ({doc_type.value})")
        print(f"❓ Nombre de questions: {num_questions}")
        print(f"{'='*70}\n")
        
        # Étape 1: OCR
        print("🔍 ÉTAPE 1/3: OCR avec détection automatique...")
        doc_id, ocr_text, force_ocr_used = perform_ocr(file)
        print(f"✅ OCR terminé: {len(ocr_text):,} caractères")
        
        # Étape 2: Extraction
        print(f"\n🤖 ÉTAPE 2/3: Extraction avec OpenAI...")
        metadata = summarize_and_qa(doc_id, ocr_text, doc_type=doc_type.value)
        
        # Enrichir métadonnées
        metadata["force_full_page_ocr"] = force_ocr_used
        metadata["doc_type_label"] = doc_type_label
        metadata["num_questions"] = num_questions
        metadata["filename"] = file.filename
        metadata["ocr_info"] = {
            "mode": "full_page" if force_ocr_used else "text_extraction",
            "description_ar": "OCR كامل على الصور" if force_ocr_used else "استخراج من طبقة النص",
            "description_en": "Full OCR on images" if force_ocr_used else "Text layer extraction"
        }
        
        print(f"✅ Extraction terminée")
        
        # Étape 3: Indexation
        print(f"\n🗂️ ÉTAPE 3/3: Indexation vectorielle...")
        embed_and_index(doc_id, ocr_text)
        print(f"✅ Indexation terminée")
        
        print(f"\n{'='*70}")
        print(f"✅ TRAITEMENT COMPLET RÉUSSI!")
        print(f"{'='*70}\n")
        
        return metadata
    
    except Exception as e:
        import traceback
        print(f"\n{'='*70}")
        print(f"❌ ERREUR")
        print(f"{'='*70}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erreur: {str(e)}")

@router.get("/document_types")
async def get_document_types():
    """Retourne la liste des types de documents"""
    return {
        "types": [
            {
                "value": doc_type.value,
                "label": DOC_TYPE_LABELS[doc_type.value],
                "label_en": doc_type.value.replace('_', ' ').title(),
                "num_questions": DOC_TYPE_QUESTIONS_COUNT[doc_type.value]
            }
            for doc_type in DocumentType
        ]
    }

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "AIDSMO RAG Mining API"
    }