"""
Questions par type de document (exactement comme votre Colab)
"""
from typing import List, Dict

# Types (exactement comme Colab)
DOCUMENT_TYPES = {
    "studies": "الدراسات",
    "national_reports": "التقارير الوطنية",
    "scientific_papers": "الأوراق والأبحاث العلمية",
    "scientific_materials": "المواد العلمية",
    "magazines": "المجلات",
    "mining_laws": "القوانين والتشريعات"
}

# Questions en arabe (exactement comme Colab)
QUESTIONS_BY_TYPE = {
    "studies": [
        "ما ملخص هذه الدراسة؟",
        "ما أهم البيانات أو الحقائق التي تم عرضها؟",
        "ما أهم النتائج أو المؤشرات الفنية التي خلصت إليها الدراسة؟",
        "ما التوصيات أو الحلول المقترحة؟",
        "ما القيمة أو الفائدة العملية لهذه الدراسة بالنسبة للقطاع؟",
        "كيف يمكن توظيف مخرجات الدراسة في تحسين العمل أو اتخاذ القرارات؟"
    ],
    "national_reports": [
        "ما أهم النقاط التي تناولها التقرير؟",
        "ما الهدف الأساسي من التقرير؟",
        "ما أبرز الأرقام أو المؤشرات المهمة فيه؟",
        "ما أهم الإنجازات أو التطورات التي يعرضها؟",
        "ما التوصيات الرئيسية؟",
        "كيف يمكن أن يدعم التقرير التخطيط أو السياسات المستقبلية؟"
    ],
    "scientific_papers": [
        "ما ملخص الورقة العلمية؟",
        "ما أهم النتائج أو المخرجات الفنية؟",
        "ما المقترحات أو الدراسات المستقبلية التي أوصى بها البحث؟"
    ],
    "scientific_materials": [
        "ما أهم المفاهيم أو المعلومات الفنية الواردة فيها؟",
        "ما الأنشطة أو الأمثلة العملية التي تحتويها المادة؟",
        "كيف يمكن تطبيق ما ورد في المادة في الواقع العملي أو بيئة العمل؟"
    ],
    "magazines": [
        "ما أهم موضوعات هذا العدد؟",
        "ما أبرز الموضوعات أو القضايا التي يتناولها هذا العدد؟",
        "ما المقالات أو الدراسات الأكثر ارتباطاً بقطاع التعدين؟"
    ],
    "mining_laws": [
        "ما الإطار القانوني الذي ينظّم القطاع في هذه الوثيقة؟",
        "ما الحقوق والالتزامات التي يحددها القانون للمستثمرين والعاملين؟",
        "ما الإجراءات التنظيمية (التراخيص، الرقابة، العقوبات) التي ينص عليها؟"
    ]
}

def get_questions(doc_type: str, language: str = "ar") -> List[str]:
    """Récupère les questions pour un type"""
    return QUESTIONS_BY_TYPE.get(doc_type, QUESTIONS_BY_TYPE["studies"])

def get_document_type_label(doc_type: str) -> str:
    """Récupère le label arabe"""
    return DOCUMENT_TYPES.get(doc_type, doc_type)

def validate_document_type(doc_type: str) -> str:
    """Valide le type de document"""
    if doc_type in DOCUMENT_TYPES:
        return doc_type
    print(f"⚠️ Type '{doc_type}' inconnu → 'studies' par défaut")
    return "studies"