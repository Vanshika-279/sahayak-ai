"""Scheme-aware RAG pipeline with Telugu/English matching and evidence validation."""

import re
import time
import uuid
import unicodedata

from database import models
from database.chroma_db import store
from services import llm_service
from services.embedding_service import embedder
from utils import language as L


# ============================================================
# SESSION MEMORY
# ============================================================

SESSIONS = {}
TTL = 3600


# ============================================================
# LANGUAGE LABELS
# ============================================================

LABEL = {
    "en": {
        "eligibility": "Who can apply",
        "benefits": "Benefits",
        "documents": "Documents needed",
        "where": "Where to apply",
        "process": "Steps to apply",
        "dept": "Department",
        "site": "Official website"
    },
    "te": {
        "eligibility": "ఎవరు అర్హులు",
        "benefits": "ప్రయోజనాలు",
        "documents": "కావలసిన పత్రాలు",
        "where": "ఎక్కడ దరఖాస్తు చేయాలి",
        "process": "దరఖాస్తు విధానం",
        "dept": "శాఖ",
        "site": "అధికారిక వెబ్‌సైట్"
    }
}


# ============================================================
# STANDARD RESPONSES
# ============================================================

UNVERIFIED = {
    "en": (
        "Sorry, I could not verify this from the official "
        "information I have. Please ask at your village or "
        "ward secretariat, or check an official government website."
    ),
    "te": (
        "క్షమించండి, నా వద్ద ఉన్న అధికారిక సమాచారంతో దీన్ని "
        "ధృవీకరించలేకపోయాను. దయచేసి మీ గ్రామ/వార్డు "
        "సచివాలయంలో అడగండి లేదా అధికారిక ప్రభుత్వ వెబ్‌సైట్ చూడండి."
    )
}

CLARIFY = {
    "en": (
        "Which scheme are you asking about? For example, "
        "old-age pension, widow pension, disability pension, "
        "health, housing, education, or food schemes."
    ),
    "te": (
        "మీరు ఏ పథకం గురించి అడుగుతున్నారు? ఉదాహరణకు "
        "వృద్ధాప్య పెన్షన్, వితంతు పెన్షన్, దివ్యాంగుల పెన్షన్, "
        "ఆరోగ్యం, గృహ నిర్మాణం, విద్య లేదా ఆహార పథకాలు."
    )
}

PRIVATE = {
    "en": (
        "I cannot check your real pension account. Please ask "
        "at your village or ward secretariat. The Status page "
        "here shows only practice (demo) records."
    ),
    "te": (
        "మీ నిజమైన పెన్షన్ ఖాతాను నేను చూడలేను. దయచేసి "
        "గ్రామ/వార్డు సచివాలయంలో అడగండి. ఇక్కడి స్థితి "
        "పేజీలో నమూనా (డెమో) రికార్డులు మాత్రమే ఉన్నాయి."
    )
}


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(value):
    """
    Normalize English and Telugu text.

    Important:
    Preserve Unicode combining marks.
    Telugu vowel signs must not be deleted.
    """

    value = str(value or "").lower()

    # Normalize Unicode representations.
    value = unicodedata.normalize("NFKC", value)

    # Remove invisible characters.
    value = value.replace("\u200c", "")
    value = value.replace("\u200d", "")
    value = value.replace("\ufeff", "")

    cleaned = []

    for char in value:

        category = unicodedata.category(char)

        # Preserve letters, numbers, combining marks and spaces.
        if (
            char.isalnum()
            or category.startswith("M")
            or char.isspace()
        ):
            cleaned.append(char)
        else:
            cleaned.append(" ")

    value = "".join(cleaned)

    return " ".join(value.split())


# ============================================================
# GENERAL CONVERSATION DETECTION
# ============================================================

CONVERSATION_PHRASES = [
    # English greetings
    "hi",
    "hello",
    "hey",
    "good morning",
    "good afternoon",
    "good evening",

    # English general conversation
    "how are you",
    "what is your name",
    "who are you",
    "what can you help me with",
    "what can you do",
    "how can you help me",
    "what is your purpose",
    "can you explain things in simple telugu",
    "can you speak telugu",
    "can you help an elderly person find government benefits",
    "can you help elderly people find government benefits",
    "thank you",
    "thanks",

    # Telugu conversation
    "నమస్కారం",
    "హలో",
    "మీరు ఎలా ఉన్నారు",
    "మీ పేరు ఏమిటి",
    "మీరు ఎవరు",
    "మీరు నాకు ఎలా సహాయం చేస్తారు",
    "మీరు ఏమి చేయగలరు",
    "తెలుగులో వివరించగలరా",
    "ధన్యవాదాలు",
]


def is_conversation_message(question):
    q = normalize_text(question)

    return any(
        keyword_matches(q, phrase)
        for phrase in CONVERSATION_PHRASES
    )



def keyword_matches(question, keyword):
    """Match a keyword or phrase in English or Telugu."""

    q = normalize_text(question)
    word = normalize_text(keyword)

    if not q or not word:
        return False

    # Short English abbreviations must match whole words.
    if word.isascii() and len(word) <= 4:

        return bool(
            re.search(
                rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])",
                q
            )
        )

    return word in q


def matches_any(question, keywords):
    return any(
        keyword_matches(question, word)
        for word in keywords
    )


def localized(value, lang, fallback=""):
    """Read bilingual fields safely."""

    if isinstance(value, dict):

        return (
            value.get(lang)
            or value.get("en")
            or value.get("te")
            or fallback
        )

    if isinstance(value, str):
        return value

    return fallback


# ============================================================
# INTENT DETECTION
# ============================================================

INTENT_KEYWORDS = {

    "benefits": [
        "benefits",
        "benefit",
        "advantages",
        "uses",
        "ప్రయోజనం",
        "ప్రయోజనాలు",
        "లాభాలు",
        "ఎలాంటి ప్రయోజనాలు",
        "ఎంత సాయం",
        "ఎంత డబ్బు",
        "ఎంత మొత్తం",
        "ఏమి లభిస్తాయి",
        "ఏమి ఉపయోగం"
    ],

    "eligibility": [
        "eligibility",
        "eligible",
        "who can apply",
        "who is eligible",
        "qualification",
        "అర్హత",
        "అర్హులు",
        "ఎవరు అర్హులు",
        "ఎవరు పొందవచ్చు",
        "ఎవరికి వస్తుంది",
        "అర్హతలు",
        "ఎవరికి అర్హత ఉంటుంది"
    ],

    "documents": [
        "documents",
        "document",
        "required papers",
        "papers needed",
        "పత్రాలు",
        "కావలసిన పత్రాలు",
        "ఏ పత్రాలు",
        "ఏ డాక్యుమెంట్లు",
        "డాక్యుమెంట్స్",
        "ఏవి కావాలి"
    ],

    "where": [
        "where to apply",
        "where can i apply",
        "application office",
        "office address",
        "ఎక్కడ దరఖాస్తు",
        "ఎక్కడ అప్లై",
        "ఎక్కడ పొందాలి",
        "ఏ కార్యాలయం",
        "సచివాలయం",
        "ఎక్కడికి వెళ్లాలి"
    ],

    "process": [
        "how to apply",
        "application process",
        "steps to apply",
        "how can i apply",
        "దరఖాస్తు ఎలా",
        "ఎలా అప్లై",
        "ఎలా దరఖాస్తు",
        "దరఖాస్తు విధానం",
        "దరఖాస్తు ప్రక్రియ",
        "ఎలా పొందాలి",
        "నమోదు ఎలా"
    ]
}


def detect_intents(question):
    """Detect user intent using English and Telugu keywords."""

    try:
        detected = list(
            L.detect_intents(question) or []
        )

    except Exception as error:
        print("INTENT DETECTOR WARNING:", error)
        detected = []

    for intent, keywords in INTENT_KEYWORDS.items():

        if matches_any(question, keywords):

            if intent not in detected:
                detected.append(intent)

    valid = set(INTENT_KEYWORDS.keys())

    return [
        intent
        for intent in detected
        if intent in valid
    ]


# ============================================================
# SCHEME ALIASES - ALL 17 SCHEMES
# ============================================================

NAMED = {

    # 1. NTR Bharosa Old Age Pension
    "ap-old-age": [
        "ntr bharosa old age pension",
        "ntr bharosa old age",
        "old age pension",
        "senior citizen pension",
        "వృద్ధాప్య పెన్షన్",
        "వృద్ధుల పెన్షన్",
        "ముసలి వారి పెన్షన్",
        "ముసలివారి పెన్షన్",
        "ఎన్టీఆర్ భరోసా వృద్ధాప్య పెన్షన్",
        "ఎన్‌టీఆర్ భరోసా వృద్ధాప్య పెన్షన్"
    ],

    # 2. NTR Bharosa Widow Pension
    "ap-widow": [
        "ntr bharosa widow pension",
        "ntr bharosa widow",
        "widow pension",
        "widow scheme",
        "వితంతు పెన్షన్",
        "వితంతువుల పెన్షన్",
        "విధవ పెన్షన్",
        "వితంతు పథకం"
    ],

    # 3. NTR Bharosa Disability Pension
    "ap-disability": [
        "ntr bharosa disability pension",
        "ntr bharosa disability",
        "disability pension",
        "disabled pension",
        "divyang pension",
        "వికలాంగుల పెన్షన్",
        "దివ్యాంగుల పెన్షన్",
        "దివ్యాంగ పెన్షన్",
        "వికలాంగ పెన్షన్"
    ],

    # 4. Indira Gandhi National Old Age Pension
    "ignoaps": [
        "ignoaps",
        "indira gandhi national old age pension",
        "indira gandhi old age pension",
        "national old age pension",
        "ఇందిరా గాంధీ జాతీయ వృద్ధాప్య పెన్షన్",
        "ఇందిరా గాంధీ వృద్ధాప్య పెన్షన్"
    ],

    # 5. Indira Gandhi National Widow Pension
    "ignwps": [
        "ignwps",
        "indira gandhi national widow pension",
        "indira gandhi widow pension",
        "national widow pension",
        "ఇందిరా గాంధీ జాతీయ వితంతు పెన్షన్",
        "ఇందిరా గాంధీ వితంతు పెన్షన్"
    ],

    # 6. Indira Gandhi National Disability Pension
    "igndps": [
        "igndps",
        "indira gandhi national disability pension",
        "indira gandhi disability pension",
        "national disability pension",
        "ఇందిరా గాంధీ జాతీయ దివ్యాంగుల పెన్షన్",
        "ఇందిరా గాంధీ దివ్యాంగుల పెన్షన్"
    ],

    # 7. Annapurna Scheme
    "annapurna": [
        "annapurna scheme",
        "annapurna yojana",
        "annapurna",
        "అన్నపూర్ణ పథకం",
        "అన్నపూర్ణ యోజన",
        "అన్నపూర్ణ"
    ],

    # 8. Ayushman Bharat PM-JAY
    "pmjay-70": [
        "ayushman bharat pm jay",
        "ayushman bharat pmjay",
        "ayushman bharat",
        "pm jay",
        "pm-jay",
        "pmjay",
        "ayushman",
        "senior citizen health scheme",
        "ఆయుష్మాన్ భారత్",
        "ఆయుష్మాన్",
        "ఆరోగ్య బీమా పథకం",
        "డెబ్బై ఏళ్లు పైబడిన వారికి ఆరోగ్య పథకం",
        "70 plus health scheme"
    ],

    # 9. Dr. NTR Vaidya Seva
    "ntr-vaidya": [
        "dr ntr vaidya seva",
        "ntr vaidya seva",
        "vaidya seva",
        "aarogyasri",
        "aarogya sri",
        "ఆరోగ్యశ్రీ",
        "ఆరోగ్య శ్రీ",
        "ఎన్టీఆర్ వైద్య సేవ",
        "ఎన్‌టీఆర్ వైద్య సేవ",
        "వైద్య సేవ పథకం"
    ],

    # 10. National Food Security Act
    "nfsa": [
        "national food security act",
        "national food security",
        "food security act",
        "nfsa",
        "ration card",
        "ration",
        "రేషన్ కార్డు",
        "రేషన్",
        "ఆహార భద్రత చట్టం",
        "ఆహార భద్రత పథకం",
        "బియ్యం పథకం",
        "ఉచిత రేషన్"
    ],

    # 11. PM-KISAN
    "pm-kisan": [
        "pm kisan",
        "pm-kisan",
        "pmkisan",
        "pm kisaan",
        "pradhan mantri kisan samman nidhi",
        "pradhan mantri kisan sammaan nidhi",
        "kisan samman nidhi",
        "kisan scheme",
        "farmer income support",
        "farmer scheme",
        "పీఎం కిసాన్",
        "పిఎం కిసాన్",
        "పి ఎం కిసాన్",
        "ప్రధాన మంత్రి కిసాన్",
        "ప్రధానమంత్రి కిసాన్",
        "కిసాన్ సమ్మాన్ నిధి",
        "కిసాన్ సమ్మాన్ నిధి పథకం",
        "కిసాన్ పథకం",
        "రైతుల పథకం",
        "రైతులకు పెట్టుబడి సాయం",
        "రైతులకు ఆర్థిక సహాయం"
    ],

    # 12. PMKVY 4.0
    "pmkvy-4": [
        "pmkvy 4.0",
        "pmkvy 4",
        "pmkvy",
        "pm k v y",
        "pradhan mantri kaushal vikas yojana",
        "kaushal vikas yojana",
        "skill development scheme",
        "skill training scheme",
        "ప్రధాన మంత్రి కౌశల్ వికాస్ యోజన",
        "ప్రధాన మంత్రి కౌశల్ వికాస్",
        "కౌశల్ వికాస్",
        "నైపుణ్య అభివృద్ధి పథకం",
        "నైపుణ్య శిక్షణ",
        "యువతకు నైపుణ్య శిక్షణ"
    ],

    # 13. PMAY-Gramin
    "pmay-g": [
        "pmay",
        "housing",
        "awas yojana",
        "గృహ నిర్మాణ",
        "pmay gramin",
        "pmay-gramin",
        "pmay g",
        "pmay-g",
        "pmay rural",
        "pradhan mantri awas yojana gramin",
        "pradhan mantri awas yojana rural",
        "rural housing scheme",
        "ప్రధాన మంత్రి ఆవాస్ యోజన గ్రామీణ",
        "గ్రామీణ ప్రధాన మంత్రి ఆవాస్ యోజన",
        "పీఎంఏవై గ్రామీణ",
        "గ్రామీణ గృహ నిర్మాణ పథకం",
        "గ్రామాల్లో ఇళ్ల పథకం"
    ],

    # 14. PMAY-Urban 2.0
    "pmay-u-2": [
        "pmay",
        "housing",
        "awas yojana",
        "గృహ నిర్మాణ",
        "pmay urban 2.0",
        "pmay urban",
        "pmay-urban",
        "pmay u",
        "pmay-u",
        "pmay u 2",
        "pmay-u-2",
        "pradhan mantri awas yojana urban",
        "urban housing scheme",
        "ప్రధాన మంత్రి ఆవాస్ యోజన అర్బన్",
        "పీఎంఏవై అర్బన్",
        "పట్టణ గృహ నిర్మాణ పథకం",
        "పట్టణాల్లో ఇళ్ల పథకం"
    ],

    # 15. PM Matru Vandana Yojana
    "pmmvy": [
        "pmmvy",
        "pm matru vandana",
        "matru vandana yojana",
        "pradhan mantri matru vandana yojana",
        "maternity benefit scheme",
        "pregnancy benefit scheme",
        "ప్రధాన మంత్రి మాతృ వందన యోజన",
        "ప్రధాన మంత్రి మాతృ వందన",
        "మాతృ వందన యోజన",
        "మాతృ వందన",
        "గర్భిణీ స్త్రీల పథకం",
        "గర్భిణీలకు ఆర్థిక సహాయం",
        "తల్లుల పథకం"
    ],

    # 16. Sukanya Samriddhi Yojana
    "sukanya": [
        "sukanya samriddhi yojana",
        "sukanya samriddhi",
        "sukanya account",
        "sukanya",
        "ssa account",
        "girl child savings scheme",
        "సుకన్య సమృద్ధి యోజన",
        "సుకన్య సమృద్ధి",
        "సుకన్య ఖాతా",
        "ఆడపిల్లల పొదుపు పథకం",
        "బాలికల పొదుపు పథకం",
        "ఆడపిల్లల కోసం పొదుపు"
    ],

    # 17. National Scholarship Portal
    "nsp": [
        "national scholarship portal",
        "national scholarship",
        "scholarship portal",
        "scholarship scheme",
        "scholarships",
        "scholarship",
        "nsp",
        "student scholarship",
        "student financial assistance",
        "నేషనల్ స్కాలర్షిప్",
        "నేషనల్ స్కాలర్‌షిప్",
        "నేషనల్ స్కాలర్షిప్ పోర్టల్",
        "నేషనల్ స్కాలర్‌షిప్ పోర్టల్",
        "జాతీయ స్కాలర్‌షిప్ పోర్టల్",
        "జాతీయ ఉపకార వేతనాలు",
        "ఉపకార వేతనాలు",
        "స్కాలర్షిప్",
        "స్కాలర్‌షిప్",
        "స్కాలర్షిప్ పథకం",
        "విద్యార్థుల స్కాలర్షిప్",
        "విద్యార్థుల ఉపకార వేతనాలు",
        "చదువుకు ఆర్థిక సహాయం"
    ]
}


# ============================================================
# FOLLOW-UP DETECTION
# ============================================================

def is_followup(question):
    """True when a message likely continues the previous topic."""
    cues = [
        "yes", "no", "i am", "i have", "what about", "that", "this", "it",
        "how much", "when", "age",
        "అవును", "లేదు", "కాదు", "ఉంది", "నాకు", "నేను", "మరి", "దీని",
        "దానికి", "అది", "ఎప్పుడు", "ఎంత", "ఏళ్", "సంవత్సర", "వయస్సు", "వయసు"
    ]
    return bool(re.search(r"\d", question)) or matches_any(question, cues)


# ============================================================
# SCHEME IDENTIFICATION
# ============================================================

def find_schemes(q, focus, intents=None):
    """Identify the most relevant scheme."""

    normalized_question = normalize_text(q)

    # Longest matched phrase for each scheme.
    found = {}

    for scheme_id, aliases in NAMED.items():
        for alias in aliases:
            normalized_alias = normalize_text(alias)

            if normalized_alias and keyword_matches(
                normalized_question,
                normalized_alias
            ):
                if len(normalized_alias) > len(found.get(scheme_id, "")):
                    found[scheme_id] = normalized_alias

    # Drop a scheme only when its phrase is part of another scheme's
    # longer phrase ("old age pension" inside "national old age pension").
    selected = [
        scheme_id
        for scheme_id, alias in found.items()
        if not any(
            other != scheme_id and alias != other_alias and alias in other_alias
            for other, other_alias in found.items()
        )
    ]

    # "NTR Bharosa" named alongside a national scheme means the AP pension.
    if selected and matches_any(
        q, ["ntr bharosa", "ఎన్టీఆర్ భరోసా", "ఎన్‌టీఆర్ భరోసా"]
    ) and not any(s.startswith("ap-") for s in selected):
        selected.insert(0, "ap-old-age")

    if selected:

        # "I have a ration card" answers a question; it is not a new topic.
        has_card = matches_any(
            q,
            ["ఉంది", "లేదు", "i have", "i do not have", "i don't have"]
        )

        if focus and selected == ["nfsa"] and has_card:
            return focus, "followup"

        return selected, "named"

    # Broad NTR Bharosa question.
    if matches_any(
        q,
        [
            "ntr bharosa",
            "ఎన్టీఆర్ భరోసా",
            "ఎన్‌టీఆర్ భరోసా"
        ]
    ):

        return [
            "ap-old-age",
            "ap-widow",
            "ap-disability"
        ], "ntr-bharosa-general"

    # Unsupported topic.
    if L.has(q, L.UNSUPPORTED):
        return [], "unsupported"

    # Follow-up ordinal references.
    ordinal_words = [
        ["first", "మొదటి"],
        ["second", "రెండవ", "రెండో"],
        ["third", "మూడవ", "మూడో"]
    ]

    ordinal = [
        n
        for n, words in enumerate(ordinal_words)
        if matches_any(q, words)
    ]

    if ordinal and ordinal[0] < len(focus):
        return [focus[ordinal[0]]], "followup"

    # Existing topic detector.
    try:
        topics = L.detect_topics(q)
    except Exception as error:
        print("TOPIC DETECTOR WARNING:", error)
        topics = []

    # A health question about seniors is not a pension question.
    if "health" in topics and not matches_any(q, ["pension", "పెన్షన్"]):
        topics = [t for t in topics if t != "old_age"]

    if topics:

        selected = []

        for topic in topics:

            for scheme in models.SCHEMES:

                if scheme.get("category") == topic:

                    scheme_id = scheme.get("id")

                    if scheme_id and scheme_id not in selected:
                        selected.append(scheme_id)

        if selected:
            return selected, "topic"

    # Generic pension question.
    if L.has(q, L.PENSION) or matches_any(
        q,
        ["పెన్షన్", "pension"]
    ):

        if focus and (intents or is_followup(q)):
            return focus, "followup"

        return [], "ambiguous"

    # Contextual follow-up.
    if focus and (intents or is_followup(q)):
        return focus, "followup"

    return [], "unknown"


# ============================================================
# CATALOGUE ANSWER
# ============================================================

def compose(ids, intents, lang, question):
    """Build a direct answer from the bilingual scheme catalogue."""

    lab = LABEL[lang]
    output = []

    shown = ids[:3]

    for n, scheme_id in enumerate(shown, 1):

        if scheme_id not in models.BY_ID:
            continue

        scheme = models.BY_ID[scheme_id]

        fields = intents or [
            "benefits",
            "eligibility"
        ]

        # General question: show a useful overview.
        if len(shown) == 1 and not intents:

            fields = [
                "benefits",
                "eligibility",
                "documents",
                "where"
            ]

        block = []

        heading = localized(
            scheme.get("name"),
            lang,
            scheme_id
        )

        if len(shown) > 1:
            heading = f"{n}. {heading}"

        block.append(heading)

        for field in fields:

            if field not in lab:
                continue

            if field not in scheme:
                continue

            value = localized(
                scheme.get(field),
                lang
            )

            if value:

                block.append(
                    f"{lab[field]}: {value}"
                )

        note = localized(
            scheme.get("note"),
            lang
        )

        if note and "eligibility" in fields:
            block.append(note)

        if "where" in fields:

            website = localized(
                scheme.get("website"),
                lang
            )

            department = localized(
                scheme.get("department"),
                lang
            )

            if website:

                block.append(
                    f"{lab['site']}: {website}"
                )

            if department:

                block.append(
                    f"{lab['dept']}: {department}"
                )

        output.append(
            "\n".join(block)
        )

    if L.has(question, L.DEADLINE):

        if lang == "en":

            output.append(
                "A current deadline could not be verified. "
                "Please ask at the relevant government office."
            )

        else:

            output.append(
                "ప్రస్తుత గడువును ధృవీకరించలేకపోయాను. "
                "సంబంధిత ప్రభుత్వ కార్యాలయంలో అడగండి."
            )

    if "eligibility" in intents:

        if lang == "en":

            output.append(
                "This is preliminary guidance only. "
                "The government office makes the final decision."
            )

        else:

            output.append(
                "ఇది ప్రాథమిక సమాచారం మాత్రమే. "
                "తుది నిర్ణయం ప్రభుత్వ కార్యాలయానిదే."
            )

    return "\n\n".join(
        item for item in output if item
    )


# ============================================================
# PERSONAL QUESTION DETECTION
# ============================================================

def is_personal_question(question):

    q = normalize_text(question)

    personal_patterns = [
        r"\bmy grandmother\b",
        r"\bmy grandma\b",
        r"\bmy grandfather\b",
        r"\bmy grandpa\b",
        r"\bmy mother\b",
        r"\bmy mom\b",
        r"\bmy father\b",
        r"\bmy dad\b",
        r"\bmy parents\b",
        r"\bmy family\b",
        r"\bmy wife\b",
        r"\bmy husband\b",
        r"\bmy child\b",
        r"\bmy son\b",
        r"\bmy daughter\b",
        r"\bmyself\b",
        r"\bi am\b",
        r"\bwe are\b",
        r"\bmy age\b",
        r"\bour family\b",
        r"\bin my case\b",
        r"\bam i eligible\b",
        r"\bcan my\b",
        r"\bdoes my\b",
        r"\bwill my\b"
    ]

    if any(
        re.search(pattern, q)
        for pattern in personal_patterns
    ):
        return True

    telugu_personal_terms = [
        "మా అమ్మమ్మ",
        "మా నానమ్మ",
        "మా తాతయ్య",
        "మా తాత",
        "మా అమ్మ",
        "మా నాన్న",
        "నా తల్లి",
        "నా తండ్రి",
        "నా కుటుంబం",
        "మా కుటుంబం",
        "నేను",
        "నాకు",
        "మా ఇంట్లో"
    ]

    return any(
        term in question
        for term in telugu_personal_terms
    )


# ============================================================
# CATALOGUE ANSWER CHECK
# ============================================================

def catalogue_can_answer(ids, intents, question=""):
    """
    Avoid unnecessary LLM calls for general catalogue questions.

    Personal questions still use the LLM evidence path.
    """

    if is_personal_question(question):
        return False

    if len(ids) != 1:
        return False

    scheme = models.BY_ID.get(ids[0])

    if not scheme:
        return False

    simple_fields = {
        "eligibility",
        "benefits",
        "documents",
        "where",
        "process"
    }

    # General question with no specific intent:
    # compose() will return a scheme overview.
    if not intents:

        return any(
            field in scheme and bool(
                localized(scheme.get(field), "en")
            )
            for field in simple_fields
        )

    if not set(intents).issubset(simple_fields):
        return False

    return all(
        field in scheme
        and isinstance(scheme[field], dict)
        and bool(scheme[field].get("en"))
        and bool(scheme[field].get("te"))
        for field in intents
    )


# ============================================================
# RETRIEVAL
# ============================================================

def retrieve_evidence(question, ids, intents):
    """Retrieve only documents belonging to identified schemes."""

    # Never search all documents when scheme identification failed.
    if not ids:
        return []

    topic_words = " ".join(
        localized(
            models.BY_ID[i].get("name"),
            "en",
            i
        )
        for i in ids[:3]
        if i in models.BY_ID
    )

    query = (
        f"{question} {topic_words} {' '.join(intents)}"
    )

    hits = []

    for scheme_id in ids[:3]:

        if scheme_id not in models.BY_ID:
            continue

        try:

            scheme_hits = store.search(
                query,
                4,
                [scheme_id]
            )

            hits.extend(scheme_hits)

        except Exception as error:

            print(
                f"RETRIEVAL WARNING [{scheme_id}]:",
                error
            )

    good = [
        hit
        for hit in hits
        if hit.get("score", 0) >= embedder.threshold
    ]

    # Enforce scheme ID filtering.
    good = [
        hit
        for hit in good
        if hit.get("meta", {}).get("scheme_id") in ids
    ]

    unique = []
    seen = set()

    for hit in good:

        key = (
            hit.get("meta", {}).get("doc_id"),
            hit.get("text", "")
        )

        if key not in seen:

            seen.add(key)
            unique.append(hit)

    return unique


# ============================================================
# EVIDENCE CONSTRUCTION
# ============================================================

def build_evidence(hits, ids, question):

    sections = []

    for n, hit in enumerate(hits, 1):

        meta = hit.get("meta", {})

        sections.append(
            f"[Retrieved document {n}]\n"
            f"Scheme: {meta.get('scheme_name', 'Unknown')}\n"
            f"Official source: {meta.get('source_url', '')}\n"
            f"Content:\n{hit.get('text', '')}"
        )

    if ids:

        catalogue = compose(
            ids,
            [
                "eligibility",
                "benefits",
                "documents",
                "where",
                "process"
            ],
            "en",
            question
        )

        if catalogue:

            sections.append(
                "[Verified scheme catalogue]\n"
                + catalogue
            )

    return "\n\n".join(sections)


# ============================================================
# SOURCE FILTERING
# ============================================================

def collect_sources(ids, hits):
    """Return only sources belonging to identified schemes."""

    if not ids:
        return []

    sources = []
    seen = set()

    # Sources directly listed in the scheme catalogue.
    for scheme_id in ids[:3]:

        scheme = models.BY_ID.get(scheme_id)

        if not scheme:
            continue

        for url in scheme.get("sources", []):

            if url and url not in seen:

                seen.add(url)

                sources.append({
                    "url": url,
                    "title": localized(
                        scheme.get("name"),
                        "en",
                        scheme_id
                    )
                })

    # Sources from matching retrieved documents.
    for hit in hits:

        meta = hit.get("meta", {})

        # Never show another scheme's source.
        if meta.get("scheme_id") not in ids:
            continue

        url = meta.get("source_url")

        if not url or url in seen:
            continue

        seen.add(url)

        sources.append({
            "url": url,
            "title": meta.get(
                "scheme_name",
                "Official source"
            )
        })

    return sources


# ============================================================
# NUMBER VALIDATION
# ============================================================

def numbers_supported(text, evidence):
    """Reject generated answers containing unsupported numbers."""

    def extract_numbers(value):

        return {
            number.replace(",", "")
            for number in re.findall(
                r"\d[\d,]*",
                value
            )
        }

    answer_numbers = extract_numbers(text)
    evidence_numbers = extract_numbers(evidence)

    return all(
        number in evidence_numbers or len(number) == 1
        for number in answer_numbers
    )


# ============================================================
# PRIVATE STATUS DETECTION
# ============================================================

def is_private_status_question(question):

    return L.has(
        question,
        [
            "my pension status",
            "check my status",
            "payment status",
            "my application status",
            "నా పెన్షన్ స్థితి",
            "నా దరఖాస్తు స్థితి"
        ]
    )


# ============================================================
# MAIN ANSWER FUNCTION
# ============================================================

def answer(question, lang="te", session_id=None, state="AP"):

    started = time.perf_counter()

    lang = (
        lang
        if lang in L.LANGUAGES
        else "en"
    )

    question = L.redact(
        str(question or "").strip()
    )[:600]

    now = time.time()

    # --------------------------------------------------------
    # EXPIRE OLD SESSIONS
    # --------------------------------------------------------

    expired = [
        key
        for key, value in SESSIONS.items()
        if now - value["t"] > TTL
    ]

    for key in expired:
        SESSIONS.pop(key)

    session_id = session_id or uuid.uuid4().hex

    session = SESSIONS.setdefault(
        session_id,
        {
            "focus": [],
            "history": [],
            "t": now
        }
    )

    # --------------------------------------------------------
    # DETECT INTENTS AND SCHEMES
    # --------------------------------------------------------

    intents = detect_intents(question)

    ids, reason = find_schemes(
        question,
        session["focus"],
        intents
    )

    private = is_private_status_question(question)

    # --------------------------------------------------------
    # DEBUG
    # --------------------------------------------------------

    print("\n========== SCHEME DEBUG ==========")

    print("QUESTION:", question)
    print("NORMALIZED:", normalize_text(question))
    print("LANGUAGE:", lang)
    print("DETECTED INTENTS:", intents)
    print("DETECTED IDS:", ids)
    print("DETECTION REASON:", reason)
    print("PRIVATE QUESTION:", private)

    for scheme_id in ids:

        print(
            f"CATALOGUE CHECK [{scheme_id}]:",
            scheme_id in models.BY_ID
        )

    print(
        "CATALOGUE SCHEME COUNT:",
        len(models.BY_ID)
    )

    print("==================================\n")

    # --------------------------------------------------------
    # RESPONSE VARIABLES
    # --------------------------------------------------------

    text = ""
    sources = []
    hits = []
    evidence = ""

    status = "answered"
    mode = "verified-template"

    # --------------------------------------------------------
    # PRIVATE ACCOUNT STATUS
    # --------------------------------------------------------

    if private:

        text = PRIVATE[lang]
        status = "refused"

    # --------------------------------------------------------
    # GENERAL CONVERSATION
    # --------------------------------------------------------

    elif (
        is_conversation_message(question)
        and reason not in ("named", "ntr-bharosa-general", "followup")
    ):

        history = "\n".join(session["history"][-6:])
        conversation_start = time.perf_counter()

        try:
            text = llm_service.generate_conversation(
                question,
                history,
                L.LANGUAGES[lang]["name"]
            )
        except Exception as error:
            print("CONVERSATION LLM ERROR:", error)
            text = None

        if not text:
            if lang == "en":
                text = (
                    "Hello! I am Sahayak. "
                    "I can help you understand government welfare schemes, "
                    "eligibility, benefits, documents and application procedures."
                )
            else:
                text = (
                    "నమస్కారం! నేను సహాయక్. "
                    "ప్రభుత్వ సంక్షేమ పథకాలు, అర్హతలు, ప్రయోజనాలు, "
                    "కావలసిన పత్రాలు మరియు దరఖాస్తు విధానాల గురించి "
                    "మీకు సహాయం చేయగలను."
                )

        status = "conversation"
        mode = "conversation"

        print(
            "CONVERSATION TIME:",
            round(time.perf_counter() - conversation_start, 2),
            "seconds"
        )

    # --------------------------------------------------------
    # UNSUPPORTED TOPIC
    # --------------------------------------------------------

    elif reason == "unsupported":

        text = UNVERIFIED[lang]
        status = "unverified"

    # --------------------------------------------------------
    # AMBIGUOUS QUESTION
    # --------------------------------------------------------

    elif reason == "ambiguous":

        text = CLARIFY[lang]
        status = "clarify"

    # --------------------------------------------------------
    # NO SCHEME IDENTIFIED
    # --------------------------------------------------------

    elif not ids:

        text = UNVERIFIED[lang]
        status = "unverified"

        # Do not search globally.
        hits = []

    # --------------------------------------------------------
    # INVALID SCHEME ID
    # --------------------------------------------------------

    elif any(
        scheme_id not in models.BY_ID
        for scheme_id in ids
    ):

        text = UNVERIFIED[lang]
        status = "unverified"
        hits = []

    else:

        # ----------------------------------------------------
        # RETRIEVAL
        # ----------------------------------------------------

        retrieval_start = time.perf_counter()

        hits = retrieve_evidence(
            question,
            ids,
            intents
        )

        retrieval_time = (
            time.perf_counter() - retrieval_start
        )

        print(
            f"RETRIEVAL TIME: {retrieval_time:.2f} seconds"
        )

        # ----------------------------------------------------
        # DIRECT CATALOGUE ANSWER
        # ----------------------------------------------------

        if (intents or reason != "followup") and catalogue_can_answer(
            ids,
            intents,
            question
        ):

            text = compose(
                ids,
                intents,
                lang,
                question
            )

            if text.strip():

                mode = "verified-template"

                print(
                    "LLM TIME: Skipped "
                    "(answered from verified catalogue)"
                )

            else:

                text = UNVERIFIED[lang]
                status = "unverified"

        else:

            # ------------------------------------------------
            # BUILD EVIDENCE FOR PERSONAL/COMPLEX QUESTIONS
            # ------------------------------------------------

            evidence_start = time.perf_counter()

            evidence = build_evidence(
                hits,
                ids,
                question
            )

            evidence_time = (
                time.perf_counter() - evidence_start
            )

            print(
                f"EVIDENCE BUILD TIME: {evidence_time:.2f} seconds"
            )

            # -----------------------------------------------
            # CONVERSATION HISTORY
            # -----------------------------------------------

            history = "\n".join(
                session["history"][-6:]
            )

            # -----------------------------------------------
            # CALL LLM ONLY WHEN NEEDED
            # -----------------------------------------------

            llm_text = None

            if llm_service.provider() != "none":

                llm_start = time.perf_counter()

                try:

                    llm_text = llm_service.generate(
                        question,
                        evidence,
                        history,
                        L.LANGUAGES[lang]["name"]
                    )

                except Exception as error:

                    print("LLM ERROR:", error)
                    llm_text = None

                llm_time = (
                    time.perf_counter() - llm_start
                )

                print(
                    f"LLM TIME: {llm_time:.2f} seconds"
                )

            else:

                print(
                    "LLM TIME: Skipped "
                    "(provider is none)"
                )

            # -----------------------------------------------
            # VALIDATE GENERATED NUMBERS
            # -----------------------------------------------

            if llm_text and not numbers_supported(
                llm_text,
                evidence + " " + question + " " + " ".join(
                    h for h in session["history"] if h.startswith("User:")
                )
            ):

                print(
                    "LLM answer rejected: unsupported numbers"
                )

                llm_text = None

            # -----------------------------------------------
            # USE LLM OR VERIFIED CATALOGUE FALLBACK
            # -----------------------------------------------

            if llm_text and llm_text.strip():

                text = llm_text.strip()
                mode = llm_service.provider()

            else:

                fallback = compose(
                    ids,
                    intents,
                    lang,
                    question
                )

                if fallback.strip():

                    text = fallback
                    mode = "verified-template"

                else:

                    text = UNVERIFIED[lang]
                    status = "unverified"

        # ----------------------------------------------------
        # COLLECT SOURCES
        # ----------------------------------------------------

        if status == "answered":

            sources = collect_sources(
                ids,
                hits
            )

    # ========================================================
    # UPDATE SESSION
    # ========================================================

    if ids and status == "answered":
        session["focus"] = ids[:3]

    session["t"] = now

    session["history"] = (
        session["history"]
        + [
            f"User: {question}",
            f"Assistant: {text[:300]}"
        ]
    )[-8:]

    # ========================================================
    # TOTAL TIME
    # ========================================================

    total_time = (
        time.perf_counter() - started
    )

    print(
        f"RAG TOTAL TIME: {total_time:.2f} seconds"
    )

    # ========================================================
    # FINAL RESPONSE
    # ========================================================

    return {
        "session_id": session_id,
        "question": question,
        "answer": text,
        "language": lang,
        "status": status,
        "evidence_found": status == "answered",
        "sources": sources,

        "scheme_ids": (
            ids[:3]
            if status == "answered"
            else []
        ),

        "retrieved": [
            {
                "scheme": hit.get(
                    "meta", {}
                ).get(
                    "scheme_name",
                    "Unknown"
                ),

                "url": hit.get(
                    "meta", {}
                ).get(
                    "source_url",
                    ""
                ),

                "score": hit.get("score", 0),

                "text": hit.get(
                    "text",
                    ""
                )[:240]
            }

            for hit in hits[:6]
        ],

        "answer_mode": mode,
        "response_ms": int(total_time * 1000)
    }