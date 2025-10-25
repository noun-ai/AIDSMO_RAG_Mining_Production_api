import re
from typing import Tuple

try:
    from pdfminer.high_level import extract_text
    PDFMINER_OK = True
except:
    PDFMINER_OK = False

def detect_force_full_page_ocr(pdf_path: str) -> bool:
    print("\n" + "="*70)
    print(f"DETECTION OCR: {pdf_path}")
    print("="*70)
    
    if not PDFMINER_OK:
        print("pdfminer absent -> True")
        return True
    
    try:
        text = extract_text(pdf_path) or ""
        text_len = len(text)
        
        # CORRIGE: Inclure Arabic Presentation Forms
        arabic_words = re.findall(
            r'[\u0600-\u06FF\uFE70-\uFEFF\uFB50-\uFDFF]{3,}',
            text
        )
        num_ar = len(arabic_words)
        
        # Compter TOUS les caractères arabes
        arabic_chars = len(re.findall(
            r'[\u0600-\u06FF\uFE70-\uFEFF\uFB50-\uFDFF]',
            text
        ))
        no_space = re.sub(r'\s+', '', text)
        ratio = arabic_chars / max(len(no_space), 1)
        
        print(f"\nMETRIQUES:")
        print(f"  Texte: {text_len} chars")
        print(f"  Mots arabes: {num_ar}")
        print(f"  Chars arabes: {arabic_chars}")
        print(f"  Ratio arabe: {ratio:.3f}")
        print(f"  Sample: {text[:150]}")
        
        # DECISION amelioree
        if text_len > 300 and num_ar > 10 and ratio > 0.2:
            print("\nDecision: False (texte arabe OK)")
            return False
        elif text_len > 1000 and arabic_chars > 200:
            print("\nDecision: False (texte arabe detecte)")
            return False
        elif text_len > 3000:
            print("\nDecision: False (beaucoup de texte)")
            return False
        else:
            print("\nDecision: True (PDF image)")
            return True
            
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()
        return True

def ocr_with_fallback(pdf_path: str, ocr_func) -> Tuple[str, bool]:
    force = detect_force_full_page_ocr(pdf_path)
    print(f"\nDocling: force={force}")
    result = ocr_func(pdf_path, force)
    result_len = len(result or '')
    print(f"Resultat: {result_len} chars")
    
    if not force and result_len < 1000:
        print("Trop court! Retry avec True")
        result = ocr_func(pdf_path, True)
        force = True
        print(f"2eme passage: {result_len} chars")
    
    print(f"Final: force={force}\n")
    return result, force