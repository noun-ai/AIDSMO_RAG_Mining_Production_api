from pydantic import BaseModel
from typing import List, Optional, Dict

class PDFUploadResponse(BaseModel):
    doc_id: str
    title: Optional[str]
    nobda: str
    resume: str
    mots_cles: List[str]
    answers: Dict[str, str]  # q1-q5

class ChatRequest(BaseModel):
    doc_id: str
    query: str
    top_k: Optional[int] = 3

class ChatResponse(BaseModel):
    answer: str
    chunks_used: Optional[List[str]] = None