import re
import math
import collections
from typing import List
import numpy as np

# Stop words
ARABIC_STOP = set("في من على إلى عن مع كان التي الذي الذين هذا هذه ذلك تلك ثم إن أن أو و ما لا لم لن قد هل بل لكن لأن كما بين كل حتى لدى دون منذ بعض اكثر أقل حين فوق تحت نحو عدة جدا فقط قبل بعد هناك هنا ايضا كذلك لذا لذلك".split())

ENGLISH_STOP = set("the a an and or to in of for on with as at from by is are was were be been being that which who whom this these those it they them he she we you i not no but if then so such into about over under after before during within without between more most less least few many much other another same different".split())

# Normalisation arabe
DIAC_RE = re.compile(r"[\u0617-\u061A\u064B-\u0652]")
TATWEEL_RE = re.compile(r"\u0640")

def normalize_text(s: str, lang: str) -> str:
    """Nettoyage markdown + normalisation arabe"""
    # Markdown
    s = re.sub(r"```.*?```", "", s, flags=re.S)
    s = re.sub(r"^#{1,6}\s*", "", s, flags=re.M)
    s = re.sub(r"\*\*|\*", "", s)
    
    # Arabe
    if lang == "ar":
        s = TATWEEL_RE.sub("", s)
        s = DIAC_RE.sub("", s)
        s = s.replace("إ","ا").replace("أ","ا").replace("آ","ا").replace("ٱ","ا")
        s = s.replace("ة","ه").replace("ى","ي")
    
    return re.sub(r"[^\S\r\n]+", " ", s)

SENT_SPLIT_RE = re.compile(r"(?<=[\.\!\؟\?])\s+|\n+")

def split_sentences(text: str, lang: str) -> List[str]:
    """Split en phrases avec filtrage"""
    from utils.lang_detect import arabic_ratio, english_ratio
    
    sents = [s.strip() for s in SENT_SPLIT_RE.split(text) if s.strip()]
    
    if lang == "ar":
        return [s for s in sents if arabic_ratio(s) >= 0.25 and len(s) >= 20]
    else:
        return [s for s in sents if english_ratio(s) >= 0.25 and len(s) >= 20]

def tokenize(text: str, lang: str) -> List[str]:
    """Tokenization avec stop words"""
    if lang == "ar":
        toks = re.findall(r"[\u0600-\u06FF]+", text)
        return [t for t in toks if t not in ARABIC_STOP and len(t) >= 2]
    else:
        toks = re.findall(r"[A-Za-z]+", text)
        return [t.lower() for t in toks if t.lower() not in ENGLISH_STOP and len(t) >= 2]

def build_evidence(text: str, lang: str, top_k: int = 40) -> List[str]:
    """
    Extraction evidence par TF-IDF (comme votre notebook)
    """
    text = normalize_text(text, lang)
    sents = split_sentences(text, lang)
    
    if not sents:
        return []
    
    # Tokenization
    docs = [tokenize(s, lang) for s in sents]
    
    # DF (document frequency)
    N = len(docs)
    df = collections.Counter()
    for tokens in docs:
        for t in set(tokens):
            df[t] += 1
    
    # TF-IDF scores
    scores = []
    for tokens in docs:
        tf = collections.Counter(tokens)
        score = 0.0
        for t, c in tf.items():
            idf = math.log((N + 1) / (1 + df.get(t, 0))) + 1.0
            score += c * idf
        scores.append(score)
    
    # Top-K
    order = np.argsort(scores)[::-1].tolist()
    
    selected = []
    seen = set()
    
    def sig(s):
        return re.sub(r"\s+", "", s)[:80]
    
    for idx in order:
        sent = sents[idx]
        sg = sig(sent)
        if sg in seen:
            continue
        selected.append(sent)
        seen.add(sg)
        if len(selected) >= top_k:
            break
    
    return selected

def chunk_by_headings(md_text: str) -> List[str]:
    """Chunking par titres markdown (comme votre notebook)"""
    parts = re.split(r'(?=^#{1,6}\s)', md_text, flags=re.MULTILINE)
    return [p.strip() for p in parts if p.strip()]