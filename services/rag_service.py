import os
import json
import httpx
import faiss
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer
from utils.lang_detect import detect_lang

DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
API_KEY = os.getenv("OPENAI_API_KEY")
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")

# Modèle global
model = SentenceTransformer(MODEL_NAME)

def answer_with_rag(doc_id: str, query: str, top_k: int = 3) -> tuple[str, list]:
    """
    RAG Q&A (logique exacte de votre notebook Streamlit)
    """
    doc_dir = DATA_DIR / doc_id
    
    # Charger index + chunks
    if not (doc_dir / "index.faiss").exists():
        return "Document non indexé", []
    
    index = faiss.read_index(str(doc_dir / "index.faiss"))
    chunks = json.loads((doc_dir / "chunks.json").read_text(encoding='utf-8'))
    
    # Embedding query
    query_emb = model.encode(
        [query], 
        convert_to_numpy=True, 
        normalize_embeddings=True
    ).astype('float32')
    
    # Recherche top-K
    distances, indices = index.search(query_emb, top_k)
    
    # Contexte
    retrieved_chunks = [chunks[i] for i in indices[0] if i < len(chunks)]
    context = "\n\n".join([c.replace("<!-- image -->", "") for c in retrieved_chunks])
    
    # Détection langue query
    lang = detect_lang(query)
    
    # Prompt (comme votre llm_answer)
    if lang == "ar":
        system = "أجب بإيجاز وبالعربية اعتماداً فقط على السياق الموفر لك. مع عدم الاعتماد فقط على تشابه حرفي بين السؤال و السياق لإيجاد الاجابة. إن لم تجد الإجابة فقل: لا أجد الإجابة في النص."
        user = f"السياق:\n{context}\n\nالسؤال: {query}"
    else:
        system = "Answer concisely in English using ONLY the context. If not found, say: Not found in the text."
        user = f"Context:\n{context}\n\nQuestion: {query}"
    
    # OpenAI
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-4o-mini",
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ]
    }
    
    try:
        with httpx.Client(timeout=120.0) as client:
            r = client.post("https://api.openai.com/v1/chat/completions", 
                           headers=headers, json=payload)
            r.raise_for_status()
            answer = r.json()["choices"][0]["message"]["content"]
            return answer.strip(), retrieved_chunks
    except Exception as e:
        # Fallback extractif (comme votre notebook)
        return context.split("\n\n")[0][:2000], retrieved_chunks