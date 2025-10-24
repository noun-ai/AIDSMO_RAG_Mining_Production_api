import tempfile
import hashlib
import os
from pathlib import Path
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions

DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))

def perform_ocr(file) -> tuple[str, str]:
    """
    OCR via Docling + Tesseract ara+eng (exactement comme votre notebook)
    Returns: (doc_id, markdown_text)
    """
    # Sauvegarder temporairement
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(file.file.read())
        tmp_path = tmp.name
    
    # Générer doc_id SHA1
    with open(tmp_path, 'rb') as f:
        doc_id = f"sha1:{hashlib.sha1(f.read()).hexdigest()}"
    
    # Créer dossier doc
    doc_dir = DATA_DIR / doc_id
    doc_dir.mkdir(parents=True, exist_ok=True)
    
    # Configuration OCR (identique à votre notebook)
    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = True
    pipeline_options.do_table_structure = True
    pipeline_options.table_structure_options.do_cell_matching = True
    
    ocr_options = TesseractCliOcrOptions(
        force_full_page_ocr=True,
        lang=["ara", "eng"]
    )
    pipeline_options.ocr_options = ocr_options
    
    # Conversion
    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
    )
    
    doc = converter.convert(tmp_path).document
    markdown_text = doc.export_to_markdown()
    
    # Sauvegarder OCR
    (doc_dir / "ocr.txt").write_text(markdown_text, encoding='utf-8')
    
    # Nettoyer
    os.unlink(tmp_path)
    
    return doc_id, markdown_text