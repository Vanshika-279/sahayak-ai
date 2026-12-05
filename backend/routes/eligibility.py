"""Preliminary eligibility guidance. Takes only age, state, category and yes/no answers; stores nothing."""
from database import models
from routes.common import ApiError, body

EXTRA = {"widow": ("Are you a widow?", "మీరు వితంతువా?"),
         "disability40": ("Do you have a SADAREM certificate showing 40% or more disability?", "మీకు 40% లేదా ఎక్కువ వైకల్యం చూపే SADAREM సర్టిఫికెట్ ఉందా?"),
         "severe_disability": ("Do you have a severe or multiple disability?", "మీకు తీవ్ర లేదా బహుళ వైకల్యం ఉందా?"),
         "no_oap": ("Are you currently NOT receiving an old age pension?", "మీకు ప్రస్తుతం వృద్ధాప్య పెన్షన్ రావడం లేదా (పొందడం లేదు కదా)?")}
INCOME = ("Does your family have a rice/white ration card or meet the poverty-line condition?", "మీ కుటుంబానికి బియ్యం/తెల్ల రేషన్ కార్డు ఉందా, లేదా దారిద్ర్యరేఖకు దిగువన ఉందా?")

def evaluate(scheme, age, state, income, extras, lang="en"):
    r = scheme["rules"]; no, unknown = [], []
    t = lambda en, te: te if lang == "te" else en
    if r.get("min_age"):
        if age is None: unknown.append(t("Your age", "మీ వయస్సు"))
        elif age < r["min_age"]: no.append(t(f"Age must be at least {r['min_age']}.", f"కనీస వయస్సు {r['min_age']} ఉండాలి."))
    if r.get("states"):
        if not state: unknown.append(t("Your state", "మీ రాష్ట్రం"))
        elif state not in r["states"]: no.append(t("This scheme is only for Andhra Pradesh.", "ఈ పథకం ఆంధ్రప్రదేశ్ వారికి మాత్రమే."))
    question = lambda pair: pair[1] if lang == "te" else pair[0]
    if r.get("income"):
        if income == "no": no.append(t("The income / ration card condition is not met.", "ఆదాయం / రేషన్ కార్డు షరతు సరిపోలేదు."))
        elif income != "yes": unknown.append(question(INCOME))
    if r.get("extra"):
        a = extras.get(r["extra"])
        if a == "no": no.append(question(EXTRA[r["extra"]]) + t(" — No", " — కాదు/లేదు"))
        elif a != "yes": unknown.append(question(EXTRA[r["extra"]]))
    result = "not_eligible" if no else "more_info" if unknown else "eligible"
    return {"scheme_id": scheme["id"], "name": scheme["name"][lang], "result": result, "reasons": no, "missing": unknown,
            "documents": scheme["documents"][lang], "where": scheme["where"][lang], "sources": scheme["sources"]}

async def questions(request):
    cat = request.query_params.get("category", "old_age"); lang = "te" if request.query_params.get("language") == "te" else "en"
    i = 1 if lang == "te" else 0
    extras = {s["rules"]["extra"] for s in models.SCHEMES if s["category"] == cat and "extra" in s["rules"]}
    return {"income": INCOME[i], "extras": [{"id": e, "question": EXTRA[e][i]} for e in sorted(extras)]}

async def check(request):
    d = await body(request)
    age = d.get("age")
    if age in ("", None): age = None
    else:
        try: age = int(age)
        except (ValueError, TypeError): raise ApiError(400, "Age must be a number.")
        if not 0 <= age <= 120: raise ApiError(400, "Please enter an age between 0 and 120.")
    lang = "te" if d.get("language") == "te" else "en"
    extras = d.get("extras") if isinstance(d.get("extras"), dict) else {}
    results = [evaluate(s, age, d.get("state"), d.get("income"), extras, lang) for s in models.SCHEMES if s["category"] == d.get("category")]
    if not results: raise ApiError(400, "Unknown category.")
    note = ("ఇది ప్రాథమిక మార్గదర్శకం మాత్రమే, అధికారిక అర్హత నిర్ణయం కాదు." if lang == "te"
            else "This is preliminary guidance, not an official government eligibility decision.")
    return {"results": results, "disclaimer": note}

ROUTES = [("GET", "/api/eligibility/questions", questions), ("POST", "/api/eligibility", check)]
