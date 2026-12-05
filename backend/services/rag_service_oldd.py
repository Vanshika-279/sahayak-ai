
"""RAG pipeline with scheme-aware retrieval, conversation memory and evidence validation."""

import re
import time
import uuid

from database import models
from database.chroma_db import store
from services import llm_service
from services.embedding_service import embedder
from utils import language as L


# --------------------------------------------------
# SESSION MEMORY
# --------------------------------------------------

SESSIONS = {}
TTL = 3600


# --------------------------------------------------
# LANGUAGE LABELS
# --------------------------------------------------

LABEL = {
    "en": {
        "eligibility": "Who can apply",
        "benefits": "Benefit",
        "documents": "Documents needed",
        "where": "Where to apply",
        "process": "Steps to apply",
        "dept": "Department",
        "site": "Official website"
    },
    "te": {
        "eligibility": "ఎవరు అర్హులు",
        "benefits": "ప్రయోజనం",
        "documents": "కావలసిన పత్రాలు",
        "where": "ఎక్కడ దరఖాస్తు చేయాలి",
        "process": "దరఖాస్తు విధానం",
        "dept": "శాఖ",
        "site": "అధికారిక వెబ్‌సైట్"
    }
}


# --------------------------------------------------
# STANDARD RESPONSES
# --------------------------------------------------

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
        "Which help are you asking about: old age pension, "
        "widow pension, disability pension, health, or food?"
    ),
    "te": (
        "మీరు దేని గురించి అడుగుతున్నారు: వృద్ధాప్య పెన్షన్, "
        "వితంతు పెన్షన్, దివ్యాంగుల పెన్షన్, ఆరోగ్యం, లేదా ఆహారం?"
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


# --------------------------------------------------
# EXPLICIT SCHEME NAME MAPPING
# --------------------------------------------------

NAMED = {
    "ap-old-age": [
        "ntr bharosa",
        "ntr bharosa pension",
        "ntr bharosa old age",
        "ఎన్టీఆర్ భరోసా",
        "ఎన్‌టీఆర్ భరోసా"
    ],

    "ignoaps": [
        "ignoaps",
        "national old age"
    ],

    "ignwps": [
        "ignwps",
        "national widow"
    ],

    "igndps": [
        "igndps",
        "national disability"
    ],

    "annapurna": [
        "annapurna",
        "అన్నపూర్ణ"
    ],

    "pmjay-70": [
        "ayushman",
        "pm-jay",
        "pmjay",
        "ఆయుష్మాన్"
    ],

    "ntr-vaidya": [
        "vaidya seva",
        "aarogyasri",
        "వైద్య సేవ",
        "ఆరోగ్యశ్రీ"
    ],

    "nfsa": [
        "nfsa",
        "food security"
    ]
}


# --------------------------------------------------
# SCHEME IDENTIFICATION
# --------------------------------------------------

def find_schemes(q, focus):
    """
    Identify the scheme before retrieving evidence.

    Priority:
    1. Explicit scheme name
    2. Follow-up reference
    3. Detected topic
    4. Pension-related question
    5. Conversation context
    """

    if L.has(q, L.UNSUPPORTED):
        return [], "unsupported"

    named = [
        scheme_id
        for scheme_id, words in NAMED.items()
        if L.has(q, words)
    ]

    if named:
        return named, "named"

    ordinal_words = [
        ["first", "మొదటి"],
        ["second", "రెండవ", "రెండో"],
        ["third", "మూడవ", "మూడో"]
    ]

    ordinal = [
        n for n, words in enumerate(ordinal_words)
        if L.has(q, words)
    ]

    if ordinal and ordinal[0] < len(focus):
        return [focus[ordinal[0]]], "followup"

    topics = L.detect_topics(q)

    if topics:
        selected = []

        for topic in topics:
            for scheme in models.SCHEMES:
                if scheme["category"] == topic:
                    scheme_id = scheme["id"]

                    if scheme_id not in selected:
                        selected.append(scheme_id)

        if selected:
            return selected, "topic"

    if L.has(q, L.PENSION):

        if focus:
            return focus, "followup"

        if L.detect_intents(q):
            return ["ap-old-age", "ignoaps"], "pension"

        return [], "ambiguous"

    if focus and L.detect_intents(q):
        return focus, "followup"

    return [], "unknown"


# --------------------------------------------------
# VERIFIED CATALOGUE ANSWER
# --------------------------------------------------

def compose(ids, intents, lang, question):
    """
    Build an answer from the verified scheme catalogue.
    Used when the LLM is unavailable or its answer is rejected.
    """

    lab = LABEL[lang]
    output = []

    shown = ids[:3]

    for n, scheme_id in enumerate(shown, 1):

        if scheme_id not in models.BY_ID:
            continue

        scheme = models.BY_ID[scheme_id]

        fields = intents or ["benefits", "eligibility"]

        if len(shown) == 1 and not intents:
            fields = [
                "benefits",
                "eligibility",
                "documents",
                "where"
            ]

        block = []

        heading = scheme["name"][lang]

        if len(shown) > 1:
            heading = f"{n}. {heading}"

        block.append(heading)

        for field in fields:
            if field in scheme and field in lab:
                block.append(
                    f"{lab[field]}: {scheme[field][lang]}"
                )

        if scheme.get("note") and "eligibility" in fields:
            block.append(scheme["note"][lang])

        if "where" in fields:
            block.append(
                f"{lab['site']}: {scheme['website']}"
            )

            block.append(
                f"{lab['dept']}: {scheme['department'][lang]}"
            )

        output.append("\n".join(block))

    if L.has(question, L.DEADLINE):
        if lang == "en":
            output.append(
                "A current deadline could not be verified. "
                "Ask at the office."
            )
        else:
            output.append(
                "ప్రస్తుత గడువును ధృవీకరించలేకపోయాను. "
                "కార్యాలయంలో అడగండి."
            )

    if "eligibility" in intents:
        if lang == "en":
            output.append(
                "This is only early guidance. "
                "The government office makes the final decision."
            )
        else:
            output.append(
                "ఇది ప్రాథమిక సమాచారం మాత్రమే. "
                "తుది నిర్ణయం ప్రభుత్వ కార్యాలయానిదే."
            )

    return "\n\n".join(output)


def catalogue_can_answer(ids, intents):
    """Return True when the catalogue contains every requested field.

    Simple factual questions can then be answered without waiting for
    the LLM, avoiding slow or truncated generated answers.
    """

    simple_fields = {
        "eligibility",
        "benefits",
        "documents",
        "where",
        "process"
    }

    if len(ids) != 1 or not intents:
        return False

    if not set(intents).issubset(simple_fields):
        return False

    scheme = models.BY_ID.get(ids[0])
    if not scheme:
        return False

    return all(
        field in scheme and isinstance(scheme[field], dict)
        and bool(scheme[field].get("en")) and bool(scheme[field].get("te"))
        for field in intents
    )


# --------------------------------------------------
# RETRIEVAL
# --------------------------------------------------

def retrieve_evidence(question, ids, intents):
    """
    Retrieve relevant document chunks.

    If a scheme is identified, search only within
    that scheme's documents.

    Remove low-scoring and unrelated chunks.
    """

    topic_words = " ".join(
        models.BY_ID[i]["name"]["en"]
        for i in ids[:3]
        if i in models.BY_ID
    )

    query = f"{question} {topic_words} {' '.join(intents)}"

    hits = []

    if ids:

        for scheme_id in ids[:3]:

            scheme_hits = store.search(
                query,
                4,
                [scheme_id]
            )

            hits.extend(scheme_hits)

    else:
        hits = store.search(query, 4)

    good = [
        hit for hit in hits
        if hit.get("score", 0) >= embedder.threshold
    ]

    if ids:
        good = [
            hit for hit in good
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


# --------------------------------------------------
# EVIDENCE CONSTRUCTION
# --------------------------------------------------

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
                "[Verified scheme catalogue]\n" + catalogue
            )

    return "\n\n".join(sections)


# --------------------------------------------------
# SOURCE FILTERING
# --------------------------------------------------

def collect_sources(ids, hits):

    sources = []
    seen = set()

    for scheme_id in ids[:3]:

        if scheme_id not in models.BY_ID:
            continue

        scheme = models.BY_ID[scheme_id]

        for url in scheme.get("sources", []):

            if url and url not in seen:
                seen.add(url)

                sources.append({
                    "url": url,
                    "title": scheme["name"]["en"]
                })

    for hit in hits:

        meta = hit.get("meta", {})
        url = meta.get("source_url")

        if not url or url in seen:
            continue

        if ids and meta.get("scheme_id") not in ids:
            continue

        seen.add(url)

        sources.append({
            "url": url,
            "title": meta.get("scheme_name", "Official source")
        })

    return sources


# --------------------------------------------------
# NUMBER VALIDATION
# --------------------------------------------------

def numbers_supported(text, evidence):
    """
    Reject generated answers containing unsupported numbers.
    """

    def extract_numbers(value):
        return {
            number.replace(",", "")
            for number in re.findall(r"\d[\d,]*", value)
        }

    answer_numbers = extract_numbers(text)
    evidence_numbers = extract_numbers(evidence)

    return all(
        number in evidence_numbers or len(number) == 1
        for number in answer_numbers
    )


# --------------------------------------------------
# MAIN ANSWER FUNCTION
# --------------------------------------------------

def answer(question, lang="te", session_id=None, state="AP"):

    # Overall RAG timer
    started = time.perf_counter()

    lang = lang if lang in L.LANGUAGES else "en"

    question = L.redact(question.strip())[:600]

    now = time.time()

    # Remove expired sessions.
    expired = [
        key for key, value in SESSIONS.items()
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

    intents = L.detect_intents(question)

    # Identify the scheme.
    ids, reason = find_schemes(
        question,
        session["focus"]
    )

    # Detect private account-status questions.
    private = L.has(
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

    if reason == "unknown" and "eligibility" in intents:
        reason = "ambiguous"

    # --------------------------------------------------
    # RETRIEVAL TIMER
    # --------------------------------------------------

    retrieval_start = time.perf_counter()

    hits = retrieve_evidence(
        question,
        ids,
        intents
    )

    retrieval_time = time.perf_counter() - retrieval_start

    print(
        f"RETRIEVAL TIME: {retrieval_time:.2f} seconds"
    )

    text = ""
    sources = []
    status = "answered"
    mode = "verified-template"

    # --------------------------------------------------
    # RESPONSE DECISION
    # --------------------------------------------------

    if private:

        text = PRIVATE[lang]
        status = "refused"

    elif reason == "unsupported":

        text = UNVERIFIED[lang]
        status = "unverified"

    elif reason == "ambiguous":

        text = CLARIFY[lang]
        status = "clarify"

    elif not ids and not hits:

        text = UNVERIFIED[lang]
        status = "unverified"

    elif ids and any(i not in models.BY_ID for i in ids):

        text = UNVERIFIED[lang]
        status = "unverified"

    else:

        # --------------------------------------------------
        # EVIDENCE BUILD TIMER
        # --------------------------------------------------

        evidence_start = time.perf_counter()

        evidence = build_evidence(
            hits,
            ids,
            question
        )

        evidence_time = time.perf_counter() - evidence_start

        print(
            f"EVIDENCE BUILD TIME: {evidence_time:.2f} seconds"
        )

        # Answer straightforward catalogue questions directly.
        # This avoids slow LLM generation and prevents token-limit truncation.
        if catalogue_can_answer(ids, intents):

            text = compose(
                ids,
                intents,
                lang,
                question
            )

            mode = "verified-template"
            print("LLM TIME: Skipped (answered from verified catalogue)")

        else:
            history = "\n".join(
                session["history"][-6:]
            )

            # --------------------------------------------------
            # LLM TIMER
            # --------------------------------------------------

            llm_text = None

            if llm_service.provider() != "none":

                llm_start = time.perf_counter()

                llm_text = llm_service.generate(
                    question,
                    evidence,
                    history,
                    L.LANGUAGES[lang]["name"]
                )

                llm_time = time.perf_counter() - llm_start

                print(
                    f"LLM TIME: {llm_time:.2f} seconds"
                )

            else:
                print("LLM TIME: Skipped (provider is none)")

            # Validate generated numbers against evidence.
            if llm_text and not numbers_supported(
                llm_text,
                evidence + question
            ):
                print("LLM answer rejected: unsupported numbers")
                llm_text = None

            # Use LLM answer or verified catalogue fallback.
            if llm_text and llm_text.strip():

                text = llm_text.strip()
                mode = llm_service.provider()

            elif ids:

                text = compose(
                    ids,
                    intents,
                    lang,
                    question
                )

                mode = "verified-template"

            else:

                text = UNVERIFIED[lang]
                status = "unverified"

        if status == "answered":

            sources = collect_sources(
                ids,
                hits
            )

    # --------------------------------------------------
    # UPDATE SESSION
    # --------------------------------------------------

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

    # --------------------------------------------------
    # TOTAL RAG TIME
    # --------------------------------------------------

    total_time = time.perf_counter() - started

    print(
        f"RAG TOTAL TIME: {total_time:.2f} seconds"
    )

    # --------------------------------------------------
    # RESPONSE
    # --------------------------------------------------

    return {
        "session_id": session_id,
        "question": question,
        "answer": text,
        "language": lang,
        "status": status,
        "evidence_found": status == "answered",
        "sources": sources,
        "scheme_ids": ids[:3] if status == "answered" else [],
        "retrieved": [
            {
                "scheme": hit["meta"].get(
                    "scheme_name",
                    "Unknown"
                ),
                "url": hit["meta"].get(
                    "source_url",
                    ""
                ),
                "score": hit["score"],
                "text": hit["text"][:240]
            }
            for hit in hits[:6]
        ],
        "answer_mode": mode,
        "response_ms": int(
            total_time * 1000
        )
    }
