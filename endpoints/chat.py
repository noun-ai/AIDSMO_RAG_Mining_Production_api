from fastapi import APIRouter, HTTPException
from models.schemas import ChatRequest, ChatResponse
from services.rag_service import answer_with_rag

router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Query RAG sur un PDF spécifique
    """
    try:
        answer, chunks = answer_with_rag(
            request.doc_id, 
            request.query, 
            top_k=request.top_k or 3
        )
        
        return ChatResponse(
            answer=answer,
            chunks_used=chunks
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur chat: {str(e)}")