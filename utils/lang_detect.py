import re

ARABIC_LETTER_RE = re.compile(r"[\u0600-\u06FF]")
EN_LETTER_RE = re.compile(r"[A-Za-z]")

def arabic_ratio(s: str) -> float:
    if not s: return 0.0
    ar = len(ARABIC_LETTER_RE.findall(s))
    return ar / max(1, len(s))

def english_ratio(s: str) -> float:
    if not s: return 0.0
    en = len(EN_LETTER_RE.findall(s))
    return en / max(1, len(s))

def detect_lang(text: str) -> str:
    """Détection langue: 'ar' ou 'en'"""
    ar = arabic_ratio(text)
    en = english_ratio(text)
    
    if ar >= en and ar >= 0.15:
        return "ar"
    if en > ar and en >= 0.15:
        return "en"
    return "ar" if ar >= 0.10 else "en"