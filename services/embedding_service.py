import os
import json
import numpy as np
import faiss
from pathlib import Path
from sentence_transformers import SentenceTransformer
from utils.helpers import chunk_by_headings

DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")

# Modèle global (chargé une seule fois)
model = SentenceTransformer(MODEL_NAME)

def embed_and_index(doc_id: str, md_text: str):
    """
    Chunking + Embeddings + FAISS (logique de votre notebook)
    """
    doc_dir = DATA_DIR / doc_id
    
    # Chunking par headings
    chunks = chunk_by_headings(md_text)
    
    if not chunks:
        print(f"Aucun chunk pour {doc_id}")
        return
    
    # Embeddings avec BAAI/bge-m3
    embeddings = model.encode(
        chunks, 
        convert_to_numpy=True, 
        normalize_embeddings=True
    )
    
    # FAISS IndexFlatL2 (comme votre notebook)
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings.astype('float32'))
    
    # Sauvegarder
    faiss.write_index(index, str(doc_dir / "index.faiss"))
    (doc_dir / "chunks.json").write_text(
        json.dumps(chunks, ensure_ascii=False), 
        encoding='utf-8'
    )
    
    print(f"Indexation: {len(chunks)} chunks pour {doc_id}")