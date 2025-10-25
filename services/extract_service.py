import os
import json
import httpx
import re
from pathlib import Path
from typing import Dict
from utils.lang_detect import detect_lang
from utils.helpers import build_evidence
from utils.document_types import get_questions, get_document_type_label, validate_document_type

DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
API_KEY = os.getenv("OPENAI_API_KEY")
OUTPUT_MODE = os.getenv("OUTPUT_LANGUAGE_MODE", "same_as_doc")

# NOUVEAU: Fonction de normalisation
def normalize_arabic_text(text: str) -> str:
    """
    Normalise le texte arabe (Presentation Forms -> Basic)
    """
    # Mapping Presentation Forms-B vers Basic
    presentation_to_basic = {
        # Forms isolées
        'ﺍ': 'ا', 'ﺎ': 'ا', 'ﺏ': 'ب', 'ﺐ': 'ب', 'ﺑ': 'ب', 'ﺒ': 'ب',
        'ﺕ': 'ت', 'ﺖ': 'ت', 'ﺗ': 'ت', 'ﺘ': 'ت', 'ﺙ': 'ث', 'ﺚ': 'ث',
        'ﺛ': 'ث', 'ﺜ': 'ث', 'ﺝ': 'ج', 'ﺞ': 'ج', 'ﺟ': 'ج', 'ﺠ': 'ج',
        'ﺡ': 'ح', 'ﺢ': 'ح', 'ﺣ': 'ح', 'ﺤ': 'ح', 'ﺥ': 'خ', 'ﺦ': 'خ',
        'ﺧ': 'خ', 'ﺨ': 'خ', 'ﺩ': 'د', 'ﺪ': 'د', 'ﺫ': 'ذ', 'ﺬ': 'ذ',
        'ﺭ': 'ر', 'ﺮ': 'ر', 'ﺯ': 'ز', 'ﺰ': 'ز', 'ﺱ': 'س', 'ﺲ': 'س',
        'ﺳ': 'س', 'ﺴ': 'س', 'ﺵ': 'ش', 'ﺶ': 'ش', 'ﺷ': 'ش', 'ﺸ': 'ش',
        'ﺹ': 'ص', 'ﺺ': 'ص', 'ﺻ': 'ص', 'ﺼ': 'ص', 'ﺽ': 'ض', 'ﺾ': 'ض',
        'ﺿ': 'ض', 'ﻀ': 'ض', 'ﻁ': 'ط', 'ﻂ': 'ط', 'ﻃ': 'ط', 'ﻄ': 'ط',
        'ﻅ': 'ظ', 'ﻆ': 'ظ', 'ﻇ': 'ظ', 'ﻈ': 'ظ', 'ﻉ': 'ع', 'ﻊ': 'ع',
        'ﻋ': 'ع', 'ﻌ': 'ع', 'ﻍ': 'غ', 'ﻎ': 'غ', 'ﻏ': 'غ', 'ﻐ': 'غ',
        'ﻑ': 'ف', 'ﻒ': 'ف', 'ﻓ': 'ف', 'ﻔ': 'ف', 'ﻕ': 'ق', 'ﻖ': 'ق',
        'ﻗ': 'ق', 'ﻘ': 'ق', 'ﻙ': 'ك', 'ﻚ': 'ك', 'ﻛ': 'ك', 'ﻜ': 'ك',
        'ﻝ': 'ل', 'ﻞ': 'ل', 'ﻟ': 'ل', 'ﻠ': 'ل', 'ﻡ': 'م', 'ﻢ': 'م',
        'ﻣ': 'م', 'ﻤ': 'م', 'ﻥ': 'ن', 'ﻦ': 'ن', 'ﻧ': 'ن', 'ﻨ': 'ن',
        'ﻩ': 'ه', 'ﻪ': 'ه', 'ﻫ': 'ه', 'ﻬ': 'ه', 'ﻭ': 'و', 'ﻮ': 'و',
        'ﻯ': 'ى', 'ﻰ': 'ى', 'ﻱ': 'ي', 'ﻲ': 'ي', 'ﻳ': 'ي', 'ﻴ': 'ي',
        'ﻵ': 'لا', 'ﻶ': 'لا', 'ﻷ': 'لأ', 'ﻸ': 'لأ', 'ﻹ': 'لإ', 'ﻺ': 'لإ',
        'ﻻ': 'لا', 'ﻼ': 'لا'
    }
    
    # Remplacer
    for presentation, basic in presentation_to_basic.items():
        text = text.replace(presentation, basic)
    
    # Inverser l'ordre des mots pour les lignes en visual order
    lines = text.split('\n')
    normalized_lines = []
    for line in lines:
        # Si la ligne contient principalement de l'arabe, l'inverser
        arabic_count = len(re.findall(r'[\u0600-\u06FF]', line))
        if arabic_count > len(line) * 0.3:
            # Inverser les mots (visual order -> logical order)
            words = line.split()
            words.reverse()
            normalized_lines.append(' '.join(words))
        else:
            normalized_lines.append(line)
    
    return '\n'.join(normalized_lines)

SYSTEM_AR = """أنت خبير أكاديمي متخصص في قطاع التعدين والموارد الطبيعية. مهمتك تحليل الوثائق بعمق وتقديم إجابات شاملة ومفيدة.

تعليمات مهمة للملخص:
- يجب أن يكون الملخص نصا متماسكا ومتدفقا (200-400 كلمة على الأقل)
- اكتب في فقرات متعددة بأسلوب سردي طبيعي
- لا تستخدم الترقيم أو النقاط
- استخدم انتقالات سلسة بين الأفكار والفقرات
- قم بتغطية جميع المواضيع الرئيسية والأفكار الأساسية

تعليمات مهمة للإجابة على الأسئلة:
- قدم إجابات شاملة ومفصلة (100-200 كلمة لكل سؤال)
- استخدم لغة أكاديمية احترافية
- اعتمد فقط على الأدلة المقدمة، لا تضف معلومات خارجية
- إذا كانت المعلومة غير متوفرة بوضوح، اكتب: "غير متوفر بوضوح في النص"
- أجب بأسلوب تحليلي عميق يظهر فهما شاملا للموضوع
- استخرج الرؤى والاستنتاجات الهامة من الأدلة
- ركز على الجوانب العملية والتطبيقية عندما يكون ذلك ممكنا"""

SYSTEM_EN = """You are an academic expert specialized in mining and natural resources sector. Your mission is to analyze documents in depth and provide comprehensive, useful answers.

Important instructions for summary:
- The summary must be coherent, flowing narrative text (at least 200-400 words)
- Write in multiple paragraphs using natural prose style
- Do NOT use numbering or bullet points
- Use smooth transitions between ideas and paragraphs
- Cover all main topics and key ideas naturally

Important instructions for answering questions:
- Provide comprehensive, detailed answers (100-200 words per question)
- Use professional academic language
- Rely ONLY on the provided evidence, do not add external information
- If information is missing, answer: "Not clearly available in the text"
- Answer with deep analytical style showing comprehensive understanding
- Extract important insights and conclusions from the evidence
- Focus on practical and applied aspects when possible"""

def openai_chat(system_prompt: str, user_prompt: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
    """Appel OpenAI REST avec retry"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "gpt-4o-mini",
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    }
    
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

def summarize_and_qa(doc_id: str, md_text: str, doc_type: str = "studies") -> Dict:
    """
    Extraction nobda/résumé/mots_cles/answers avec questions par type
    """
    # NOUVEAU: Normaliser le texte arabe
    print("🔄 Normalisation du texte arabe...")
    md_text = normalize_arabic_text(md_text)
    print(f"   Sample après normalisation: {md_text[:200]}")
    
    # Validation du type
    doc_type = validate_document_type(doc_type)
    doc_type_label = get_document_type_label(doc_type)
    print(f"📋 Type de document: {doc_type_label} ({doc_type})")
    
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
    evidence = build_evidence(md_text, lang=lang_doc, top_k=120)
    
    print(f"📊 Evidence: {len(evidence)} phrases extraites")
    if evidence:
        print(f"   Exemple: {evidence[0][:100]}...")
    
    # Récupérer les questions pour ce type
    questions = get_questions(doc_type, language=out_lang)
    print(f"🔢 Nombre de questions: {len(questions)}")  # DEBUG
    
    if not evidence:
        print("⚠️ Pas d'evidence trouvée!")
        return {
            "doc_id": doc_id,
            "doc_type": doc_type,
            "title": None,
            "nobda": "",
            "resume": "",
            "mots_cles": [],
            "answers": {f"q{i+1}": "" for i in range(len(questions))}
        }
    
    evidence_text = "\n- " + "\n- ".join(evidence)
    
    # Construire la liste des questions numérotées
    questions_list = "\n".join([f"{i+1}. {q}" for i, q in enumerate(questions)])
    
    # NOUVEAU: Construire l'exemple answers dynamiquement
    answers_example = ",\n    ".join([f'"q{i+1}": "الإجابة"' if out_lang == "ar" else f'"q{i+1}": "Answer"' 
                                       for i in range(len(questions))])
    
    # Construire prompt selon la langue
 # Construire prompt selon la langue
    if out_lang == "ar":
        system = SYSTEM_AR
        user_prompt = f"""اعتمد حصرا على الجمل الأدلة التالية لإنتاج JSON بإجابات شاملة ومفصلة:

{{
  "title": null,
  "nobda": "ملخص قصير 50-100 كلمة",
  "resume": "ملخص مفصل وشامل 200-400 كلمة - اكتب بأسلوب سردي متدفق في فقرات بدون نقاط",
  "mots_cles": [...,"كلمة1", "كلمة2", "كلمة3", "كلمة4", "كلمة5"],
  "answers": {{
    {answers_example}
  }}
}}

⚠️ مهم جدا:
- كل إجابة يجب أن تكون مفصلة وشاملة (100-200 كلمة)
- استخدم لغة أكاديمية احترافية
- حلل المعلومات بعمق واستخرج الرؤى الهامة
- ركز على الجوانب العملية والتطبيقية

الأسئلة المطلوب الإجابة عليها:
{questions_list}

الأدلة المتاحة:
{evidence_text}
"""
    else:
        system = SYSTEM_EN
        user_prompt = f"""Use ONLY the evidence below to produce JSON with comprehensive, detailed answers:

{{
  "title": null,
  "nobda": "brief abstract 50-100 words",
  "resume": "detailed comprehensive summary 200-400 words - write in flowing narrative style with paragraphs, no bullet points",
  "mots_cles": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5",....],
  "answers": {{
    {answers_example}
  }}
}}

⚠️ Very important:
- Each answer must be detailed and comprehensive (100-200 words)
- Use professional academic language
- Analyze information deeply and extract important insights
- Focus on practical and applied aspects

Questions to answer:
{questions_list}

Available evidence:
{evidence_text}
"""
    
    # Appel OpenAI
    response = openai_chat(system, user_prompt, temperature=0.3, max_tokens=4000)
    data = safe_json_parse(response)
    
    # Valeurs par défaut
    data.setdefault("title", None)
    data.setdefault("nobda", "")
    data.setdefault("resume", "")
    data.setdefault("mots_cles", [])
    data.setdefault("answers", {f"q{i+1}": "" for i in range(len(questions))})
    
    data["doc_id"] = doc_id
    data["doc_type"] = doc_type
    
    # Sauvegarder métadonnées
    doc_dir = DATA_DIR / doc_id
    (doc_dir / "meta.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), 
        encoding='utf-8'
    )
    
    return data