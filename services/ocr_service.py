"""
Service OCR avec détection automatique du mode optimal
"""
import tempfile
import hashlib
import os
import json
from pathlib import Path
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions

from utils.ocr_detection import ocr_with_fallback

DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))


def _run_docling(pdf_path: str, force_full_page_ocr: bool) -> str:
    """
    OCR Docling avec paramètre force_full_page_ocr configurable
    """
    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = True
    pipeline_options.do_table_structure = True
    pipeline_options.table_structure_options.do_cell_matching = True
    
    ocr_options = TesseractCliOcrOptions(
        force_full_page_ocr=force_full_page_ocr,
        lang=["ara", "eng"]
    )
    pipeline_options.ocr_options = ocr_options
    
    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )
    
    doc = converter.convert(pdf_path).document
    return doc.export_to_markdown()


def perform_ocr(file) -> tuple[str, str, bool]:
    """
    OCR via Docling + Tesseract avec détection automatique
    
    Returns:
        tuple: (doc_id, markdown_text, force_full_page_ocr_used)
    """
    # Sauvegarder temporairement
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(file.file.read())
        tmp_path = tmp.name
    
    # Générer doc_id
    with open(tmp_path, 'rb') as f:
        doc_id = f"sha1:{hashlib.sha1(f.read()).hexdigest()}"
    
    # Créer dossier
    doc_dir = DATA_DIR / doc_id
    doc_dir.mkdir(parents=True, exist_ok=True)
    
    # Détection automatique + OCR
    print(f"\n{'='*60}")
    print(f"🔎 Détection automatique du mode OCR optimal...")
    print(f"{'='*60}")
    
    markdown_text, chosen_force = ocr_with_fallback(tmp_path, _run_docling)
    
    print(f"\n{'='*60}")
    print(f"✅ OCR terminé avec force_full_page_ocr = {chosen_force}")
    print(f"📊 Longueur finale: {len(markdown_text):,} caractères")
    print(f"{'='*60}\n")
    
    # Sauvegarder OCR
    (doc_dir / "ocr.txt").write_text(markdown_text, encoding='utf-8')
    
    # Sauvegarder métadonnées OCR
    ocr_meta = {
        "force_full_page_ocr": chosen_force,
        "markdown_length": len(markdown_text),
        "doc_id": doc_id
    }
    (doc_dir / "ocr_meta.json").write_text(
        json.dumps(ocr_meta, ensure_ascii=False, indent=2),
        encoding='utf-8'
    )
    
    # Nettoyer
    os.unlink(tmp_path)
    
    return doc_id, markdown_text, chosen_force