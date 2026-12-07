"""Language registry and keyword detection. Add a language by adding entries here."""
import re
LANGUAGES = {
    "te": {"name": "Telugu", "native": "తెలుగు", "speech": "te-IN", "tts_voice": "te-IN-ShrutiNeural", "script": r"[ఀ-౿]"},
    "en": {"name": "English", "native": "English", "speech": "en-IN", "tts_voice": "en-IN-NeerjaNeural", "script": r"[A-Za-z]"},
}
TOPICS = {
    "old_age": ["old age", "elderly", "senior", "aged", "వృద్ధాప్య", "వృద్ధు", "ముసలి"],
    "widow": ["widow", "వితంతు", "భర్త చనిపో"],
    "disability": ["disab", "handicap", "divyang", "దివ్యాంగ", "వికలాంగ", "వైకల్య"],
    "health": ["health", "hospital", "medical", "treatment", "ayushman", "vaidya", "ఆరోగ్య", "ఆసుపత్రి", "వైద్య", "చికిత్స", "ఆయుష్మాన్"],
    "food": ["food", "ration", "rice", "grain", "annapurna", "రేషన్", "బియ్యం", "ఆహార", "అన్నపూర్ణ"],
}
INTENTS = {
    "documents": ["document", "papers", "certificate", "పత్రా", "డాక్యుమెంట్", "సర్టిఫికెట్"],
    "eligibility": ["eligib", "qualify", "age", "who can", "అర్హ", "వయస్సు", "వయసు"],
    "where": ["where", "office", "contact", "website", "ఎక్కడ", "కార్యాలయ", "వెబ్"],
    "process": ["how to apply", "how do i apply", "process", "how can i get", "ఎలా"],
    "benefits": ["how much", "amount", "benefit", "money", "ఎంత డబ్బు", "ఎంత పెన్షన్", "ఎంత వస్త", "మొత్తం", "ప్రయోజన"],
}
PENSION = ["pension", "పెన్షన్", "పింఛ"]
# Subjects we hold no verified information on: never answer these from other schemes.
# (Housing, scholarships and students now have their own schemes, so they are not listed.)
UNSUPPORTED = ["farmer", "loan", "marriage", "weaver", "fisher", "passport",
               "రైతు", "రుణం", "పెళ్లి", "చేనేత", "మత్స్య"]
DEADLINE = ["deadline", "last date", "చివరి తేదీ", "గడువు"]

def has(text: str, words) -> bool:
    t = text.lower()
    return any(re.search(r"\b" + re.escape(w), t) if w.isascii() else w in t for w in words)

def detect_language(text: str, default="en") -> str:
    counts = {c: len(re.findall(v["script"], text)) for c, v in LANGUAGES.items()}
    best = max(counts, key=counts.get)
    return best if counts[best] else default

def detect_topics(text):  return [k for k, w in TOPICS.items() if has(text, w)]
def detect_intents(text):
    found = [k for k, w in INTENTS.items() if has(text, w)]
    if "benefits" in found and "eligibility" in found and not has(text, ["eligib", "age", "అర్హ", "వయ"]):
        found.remove("eligibility")
    if has(text, ["వయస్సు", "వయసు", "age"]) and "benefits" in found: found.remove("benefits")
    if "where" in found and "process" in found: found.remove("process")
    if "documents" in found and "process" in found: found.remove("process")
    if "eligibility" in found and "process" in found: found.remove("process")
    return found

def redact(text: str) -> str:
    """Strip long digit runs (Aadhaar, bank, phone numbers) before anything is stored or sent to an LLM."""
    return re.sub(r"\d(?:[\s-]?\d){7,}", "[number removed]", text)