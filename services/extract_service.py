import os
import json
import httpx
from pathlib import Path
from typing import Dict
from utils.lang_detect import detect_lang
from utils.helpers import build_evidence

DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
API_KEY = os.getenv("OPENAI_API_KEY")
print(f"🔑 DEBUG: API_KEY chargée = '{API_KEY}'")
print(f"🔑 DEBUG: Longueur = {len(API_KEY) if API_KEY else 0} caractères")
OUTPUT_MODE = os.getenv("OUTPUT_LANGUAGE_MODE", "same_as_doc")

# Questions prédéfinies (exactement comme votre notebook)
ARABIC_QS = [
    "ما هو أقوى أدوار استنتاج توصل إليه هذا الكتاب؟",
    "ما هي أهم المواضيع التي يناقشها هذا الكتاب؟",
    "كيف يمكنني استخدام محتوى هذا الكتاب في بحثي؟",
    "ما هو ملخص هذا الكتاب؟",
    "ما هي المَصْطلَحات الأكثر أهمية في هذا الكتاب؟"
]

ENGLISH_QS = [
    "What is the strongest inferential conclusion this book reaches?",
    "What are the main topics this book discusses?",
    "How can I use this book's content in my research?",
    "What is a concise summary of this book?",
    "What are the most important terms in this book?"
]
SYSTEM_AR = """أنت مساعد أكاديمي متخصص. استخدم الأدلة النصية فقط. 

**تعليمات مهمة للملخص (resume):**
- يجب أن يكون الملخص نصاً متماسكاً ومتدفقاً (200-400 كلمة على الأقل)
- اكتب في فقرات متعددة بأسلوب سردي طبيعي
- لا تستخدم الترقيم (1، 2، 3) أو النقاط (•)
- استخدم انتقالات سلسة بين الأفكار والفقرات
- قم بتغطية جميع المواضيع الرئيسية والأفكار الأساسية
- إذا غابت المعلومة، اكتب: غير متوفر بوضوح في النص"""

SYSTEM_EN = """You are an academic assistant. Use only the provided evidence.

**Important instructions for resume (summary):**
- The summary must be coherent, flowing narrative text (at least 200-400 words)
- Write in multiple paragraphs using natural prose style
- Do NOT use numbering (1, 2, 3) or bullet points (•)
- Use smooth transitions between ideas and paragraphs
- Cover all main topics and key ideas naturally
- If information is missing, answer: Not clearly available in the text"""

# la température depuis 0.1 à 0.3
def openai_chat(system_prompt: str, user_prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
    """Appel OpenAI REST avec retry - TEMPÉRATURE AUGMENTÉE + max_tokens"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "gpt-4o-mini",
        "max_tokens": max_tokens,  # Nouveau paramètre
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    }
    
    # Retry logic
    max_retries = 3
    for attempt in range(max_retries):
        try:
            with httpx.Client(timeout=120.0) as client:
                r = client.post("https://api.openai.com/v1/chat/completions", 
                               headers=headers, json=payload)
                
                if r.status_code == 429:
                    import time
                    wait = 2 ** attempt
                    print(f"Rate limit, attente {wait}s...")
                    time.sleep(wait)
                    continue
                
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            import time
            time.sleep(1)
    
    raise Exception("Max retries atteint")

def safe_json_parse(txt: str) -> Dict:
    """Parse JSON depuis réponse OpenAI"""
    import re
    try:
        m = re.search(r"\{.*\}", txt, flags=re.DOTALL)
        if m:
            return json.loads(m.group(0))
        return json.loads(txt)
    except:
        return {}

def summarize_and_qa(doc_id: str, md_text: str) -> Dict:
    """
    Extraction nobda/résumé/mots_cles/answers - VERSION AMÉLIORÉE POUR RÉSUMÉS PLUS LONGS
    """
    # Détection langue document
    lang_doc = detect_lang(md_text)
    
    # Langue de sortie
    if OUTPUT_MODE == "force_ar":
        out_lang = "ar"
    elif OUTPUT_MODE == "force_en":
        out_lang = "en"
    else:
        out_lang = lang_doc
    
    # Evidence TF-IDF 
    # Remplacer top_k=40 par top_k=120 pour plus de contexte
    evidence = build_evidence(md_text, lang=lang_doc, top_k=120)
    
    if not evidence:
        return {
            "doc_id": doc_id,
            "title": None,
            "nobda": "",
            "resume": "",
            "mots_cles": [],
            "answers": {f"q{i+1}": "" for i in range(5)}
        }
    
    evidence_text = "\n- " + "\n- ".join(evidence)
    
    # Construire prompt
    if out_lang == "ar":
        questions = ARABIC_QS
        system = SYSTEM_AR
        user = f"""
اعتمد حصراً على الجمل الأدلة التالية لإنتاج JSON:

{{
  "title": null | str,
  "nobda": str (ملخص قصير 50-100 كلمة),
  "resume": str (ملخص مفصل وشامل 200-400 كلمة - يجب أن يغطي جميع المواضيع الرئيسية بفقرات متعددة),
  "mots_cles": [str, ...] (as much as you find relevant),
  "answers": {{
    "q1": "{questions[0]}",
    "q2": "{questions[1]}",
    "q3": "{questions[2]}",
    "q4": "{questions[3]}",
    "q5": "{questions[4]}"
  }}
}}

**ملاحظة مهمة جداً:** الملخص (resume) يجب أن يكون نصاً متماسكاً ومتدفقاً في فقرات متعددة (بدون ترقيم أو نقاط). اكتب نصاً سردياً طبيعياً يغطي: السياق العام والخلفية، ثم المواضيع والأفكار الرئيسية، المنهجية أو النهج المتبع، النتائج والاستنتاجات الرئيسية، وأخيراً الأهمية والتطبيقات. استخدم انتقالات طبيعية بين الأفكار.

**مثال على الشكل المطلوب:**
"resume": "تتناول هذه الورقة موضوع... في سياق... وتهدف إلى...

تستعرض الدراسة عدة مواضيع رئيسية منها... و... كما تطرح...

من خلال المنهجية المتبعة... توصلت الورقة إلى...

تكمن أهمية هذا البحث في..."

[الأدلة]
{evidence_text}
"""
    else:
        questions = ENGLISH_QS
        system = SYSTEM_EN
        user = f"""
Use ONLY the evidence to produce JSON:

{{
  "title": null | str,
  "nobda": str (brief abstract 50-100 words),
  "resume": str (detailed comprehensive summary 200-400 words - flowing narrative without numbering, in multiple paragraphs),
  "mots_cles": [str, ...] (as much as you find relevant),
  "answers": {{
    "q1": "{questions[0]}",
    "q2": "{questions[1]}",
    "q3": "{questions[2]}",
    "q4": "{questions[3]}",
    "q5": "{questions[4]}"
  }}
}}

**Very important note:** The summary (resume) must be a coherent, flowing narrative text in multiple paragraphs (no numbering or bullet points). Write natural prose that covers: general context and background, then main topics and key ideas, methodology or approach taken, main findings and conclusions, and finally significance and applications. Use natural transitions between ideas.

**Example of desired format:**
"resume": "This paper addresses the topic of... within the context of... and aims to...

The study examines several main topics including... and... It also presents...

Through the methodology employed... the paper concludes that...

The significance of this research lies in..."


[Evidence]
{evidence_text}
"""
    
    # Appel OpenAI
    # MODIFIÉ: Appel OpenAI avec température augmentée (0.3) et max_tokens (4000)
    response = openai_chat(system, user, temperature=0.3, max_tokens=4000)
    data = safe_json_parse(response)
    
    # Valeurs par défaut
    data.setdefault("title", None)
    data.setdefault("nobda", "")
    data.setdefault("resume", "")
    data.setdefault("mots_cles", [])
    data.setdefault("answers", {f"q{i+1}": "" for i in range(5)})
    
    data["doc_id"] = doc_id
    
    # Sauvegarder métadonnées
    doc_dir = DATA_DIR / doc_id
    (doc_dir / "meta.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), 
        encoding='utf-8'
    )
    
    return data