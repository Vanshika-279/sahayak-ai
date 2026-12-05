"""Fast Telugu answers for old age pension eligibility, without an LLM."""
import re

TENS = {"పది": 10, "ఇరవై": 20, "ముప్పై": 30, "నలభై": 40, "యాభై": 50, "అరవై": 60, "డెబ్బై": 70, "ఎనభై": 80, "తొంభై": 90}
UNITS = {"ఒకటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5, "అయిదు": 5, "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9}


def find_age(q):
    m = re.search(r"(?<!\d)(\d{2,3})\s*(?:ఏళ్ల|ఏళ్ళ|ఏండ్ల|సంవత్సర)", q) or re.search(r"(?:వయస్సు|వయసు)\s*(\d{2,3})(?!\d)", q)
    if m:
        return int(m.group(1))
    for word, tens in TENS.items():
        m = re.search(word + r"\s*(\S*)", q)
        if m and ("ఏళ్" in q or "సంవత్సర" in q or "వయ" in q):
            unit = next((v for k, v in UNITS.items() if m.group(1).startswith(k)), 0)
            return tens + unit
    return None


def answer(question, evidence):
    age = find_age(question)
    asks = any(w in question for w in ("వస్తుందా", "అర్హ", "రావచ్చా", "పొందవచ్చా", "వస్తదా"))
    if age is None or not asks or "NTR Bharosa Old Age Pension" not in evidence:
        return None
    if age < 60:
        return (f"మీ వయస్సు {age} అని చెప్పారు. ఎన్టీఆర్ భరోసా వృద్ధాప్య పెన్షన్‌కు కనీసం 60 ఏళ్లు ఉండాలి. "
                "కాబట్టి ప్రస్తుతం మీకు ఈ పెన్షన్‌కు అర్హత లేకపోవచ్చు.")
    return (f"మీ వయస్సు {age} కాబట్టి వయస్సు షరతు సరిపోతుంది. "
            "మీరు ఆంధ్రప్రదేశ్ నివాసి అయి ఉండాలి, బియ్యం కార్డు లేదా ఆదాయ ధృవీకరణ పత్రం ఉండాలి. "
            "ఇతర మినహాయింపులు కూడా ఉన్నాయి. తుది నిర్ణయం ప్రభుత్వానిదే. "
            "మీ గ్రామ లేదా వార్డు సచివాలయంలో అడగండి.")