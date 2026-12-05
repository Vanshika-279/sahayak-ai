"""Writes data/schemes.json and data/sample_documents/*.txt (our summaries of official pages)."""
import json, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "data"
V = "2026-12-03"
AP_GO = "https://sspensions.ap.gov.in/SSP/Documents/GO%20MS%2043%2013.06.2024.pdf"
AP_MEMO = "https://sspensions.ap.gov.in/SSP/Downloads/Memo%20No.%203407491_New%20pension%20sanction%20guidelines_Signed.pdf"
AP_ABOUT = "https://sspensions.ap.gov.in/ssp/home/about"
NSAP = "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc2025117686801.pdf"
NHA = "https://www.nha.gov.in/img/resources/English_FAQs_related_to_the_benefits_for_senior_citizens.pdf"
NTRVS = "https://spsnellore.ap.gov.in/dr-nandamuri-taraka-rama-rao-vaidyaseva-trust/"
NFSA = "https://www.nfsa.gov.in/portal/Coverage_Entitlements_NFSA_AA"

def T(en, te): return {"en": en, "te": te}
AP_DEPT = T("Panchayat Raj & Rural Development Department, Government of Andhra Pradesh (SERP)",
            "పంచాయతీ రాజ్ మరియు గ్రామీణాభివృద్ధి శాఖ, ఆంధ్రప్రదేశ్ ప్రభుత్వం (SERP)")
RD = T("Ministry of Rural Development, Government of India", "గ్రామీణాభివృద్ధి మంత్రిత్వ శాఖ, భారత ప్రభుత్వం")
AP_APPLY = T("Your village or ward secretariat office (Swarna Grama / Swarna Ward office).",
             "మీ గ్రామ లేదా వార్డు సచివాలయం (స్వర్ణ గ్రామ / స్వర్ణ వార్డు కార్యాలయం).")
AP_PROCESS = T("1. Get the new pension form at the village/ward secretariat. 2. Submit it with documents and keep the acknowledgement. 3. Your details are checked by eKYC and staff visit your home. 4. Officers review it and the government approves. 5. You get a sanction order. Applications are taken only in announced periods: the last one found was 7 to 16 September 2026, which is over. Ask the secretariat for the next date.",
  "1. గ్రామ/వార్డు సచివాలయంలో కొత్త పెన్షన్ దరఖాస్తు ఫారం తీసుకోండి. 2. పత్రాలతో సమర్పించి రసీదు తీసుకోండి. 3. eKYC ద్వారా వివరాలు సరిచూస్తారు, సిబ్బంది మీ ఇంటికి వస్తారు. 4. అధికారులు పరిశీలించాక ప్రభుత్వం ఆమోదిస్తుంది. 5. మీకు మంజూరు ఉత్తర్వు ఇస్తారు. ప్రకటించిన సమయంలోనే దరఖాస్తులు తీసుకుంటారు: మాకు దొరికిన చివరి గడువు 2026 సెప్టెంబర్ 7 నుండి 16 వరకు, అది ముగిసింది. తదుపరి తేదీని సచివాలయంలో అడగండి.")
AP_EXCL = T("Household needs a rice card (white ration card) or income certificate. Income tax payers, government employees or pensioners, car owners and larger landowners are excluded. You must not get another pension.",
            "కుటుంబానికి బియ్యం కార్డు (తెల్ల రేషన్ కార్డు) లేదా ఆదాయ ధృవీకరణ పత్రం ఉండాలి. ఆదాయపు పన్ను కట్టేవారు, ప్రభుత్వ ఉద్యోగులు/పెన్షనర్లు, కారు ఉన్నవారు, ఎక్కువ భూమి ఉన్నవారు అర్హులు కారు. వేరే పెన్షన్ పొందకూడదు.")
NSAP_APPLY = T("Your Gram Panchayat or Municipality office.", "మీ గ్రామ పంచాయతీ లేదా మునిసిపాలిటీ కార్యాలయం.")
NSAP_PROCESS = T("The official summary says Gram Panchayats and Municipalities identify eligible people. A detailed step-by-step process could not be verified. Ask at that office.",
                 "అర్హులను గ్రామ పంచాయతీలు, మునిసిపాలిటీలు గుర్తిస్తాయని అధికారిక సమాచారం చెబుతోంది. పూర్తి దరఖాస్తు విధానం ధృవీకరించలేకపోయాం. ఆ కార్యాలయంలో అడగండి.")
NODOC = T("The required documents could not be verified from our sources. Please ask at the office.",
          "అవసరమైన పత్రాలను మా మూలాల నుండి ధృవీకరించలేకపోయాం. దయచేసి కార్యాలయంలో అడగండి.")

def S(id, cat, state, name, dept, who, elig, benefit, docs, where, process, site, sources, rules, note=None):
    return dict(id=id, category=cat, state=state, name=name, department=dept, beneficiaries=who, eligibility=elig,
                benefits=benefit, documents=docs, where=where, process=process, website=site, sources=sources,
                rules=rules, note=note, last_verified=V)

schemes = [
 S("ap-old-age","old_age","AP",T("NTR Bharosa Old Age Pension","ఎన్టీఆర్ భరోసా వృద్ధాప్య పెన్షన్"),AP_DEPT,
   T("Poor elderly people in Andhra Pradesh","ఆంధ్రప్రదేశ్‌లోని పేద వృద్ధులు"),
   T("Age 60 years or more, living in Andhra Pradesh. "+AP_EXCL["en"],"వయస్సు 60 సంవత్సరాలు లేదా ఎక్కువ, ఆంధ్రప్రదేశ్ నివాసి. "+AP_EXCL["te"]),
   T("Rs 4,000 per month.","నెలకు రూ. 4,000."),
   T("Aadhaar card (age proof), and rice card or income certificate.","ఆధార్ కార్డు (వయస్సు రుజువు), బియ్యం కార్డు లేదా ఆదాయ ధృవీకరణ పత్రం."),
   AP_APPLY,AP_PROCESS,"https://sspensions.ap.gov.in/",[AP_GO,AP_MEMO,AP_ABOUT],{"min_age":60,"states":["AP"],"income":True},
   T("The age and exclusion rules come from the portal's older 'About' page. Please confirm them at the secretariat.","వయస్సు, మినహాయింపు నియమాలు పోర్టల్‌లోని పాత పేజీ నుండి తీసుకున్నవి. సచివాలయంలో నిర్ధారించుకోండి.")),
 S("ap-widow","widow","AP",T("NTR Bharosa Widow Pension","ఎన్టీఆర్ భరోసా వితంతు పెన్షన్"),AP_DEPT,
   T("Poor widows in Andhra Pradesh","ఆంధ్రప్రదేశ్‌లోని పేద వితంతువులు"),
   T("Widow aged 18 years or more. "+AP_EXCL["en"],"18 సంవత్సరాలు లేదా ఎక్కువ వయస్సు గల వితంతువు. "+AP_EXCL["te"]),
   T("Rs 4,000 per month.","నెలకు రూ. 4,000."),
   T("Aadhaar card, husband's death certificate, husband's Aadhaar details (show them only at the office), and rice card or income certificate.","ఆధార్ కార్డు, భర్త మరణ ధృవీకరణ పత్రం, భర్త ఆధార్ వివరాలు (కార్యాలయంలో మాత్రమే చూపండి), బియ్యం కార్డు లేదా ఆదాయ ధృవీకరణ పత్రం."),
   AP_APPLY,AP_PROCESS,"https://sspensions.ap.gov.in/",[AP_GO,AP_MEMO,AP_ABOUT],{"min_age":18,"states":["AP"],"income":True,"extra":"widow"}),
 S("ap-disability","disability","AP",T("NTR Bharosa Disability Pension","ఎన్టీఆర్ భరోసా దివ్యాంగుల పెన్షన్"),AP_DEPT,
   T("Persons with disabilities in Andhra Pradesh","ఆంధ్రప్రదేశ్‌లోని దివ్యాంగులు"),
   T("Disability of 40% or more shown on a SADAREM certificate. No age limit. "+AP_EXCL["en"],"SADAREM సర్టిఫికెట్‌లో 40% లేదా ఎక్కువ వైకల్యం. వయస్సు పరిమితి లేదు. "+AP_EXCL["te"]),
   T("Rs 6,000 per month. The government order lists a higher amount (Rs 15,000) for fully disabled people confined to bed or wheelchair; one district web page shows Rs 10,000, so confirm that higher rate.","నెలకు రూ. 6,000. మంచం లేదా వీల్‌చైర్‌కే పరిమితమైన పూర్తి వైకల్యం ఉన్నవారికి ప్రభుత్వ ఉత్తర్వులో రూ. 15,000 ఉంది; ఒక జిల్లా వెబ్‌పేజీలో రూ. 10,000 ఉంది, కాబట్టి నిర్ధారించుకోండి."),
   T("Aadhaar card, SADAREM disability certificate (40% or more), and rice card or income certificate.","ఆధార్ కార్డు, SADAREM వైకల్య సర్టిఫికెట్ (40% లేదా ఎక్కువ), బియ్యం కార్డు లేదా ఆదాయ ధృవీకరణ పత్రం."),
   AP_APPLY,AP_PROCESS,"https://sspensions.ap.gov.in/",[AP_GO,AP_MEMO,AP_ABOUT],{"min_age":0,"states":["AP"],"income":True,"extra":"disability40"}),
 S("ignoaps","old_age","IN",T("Indira Gandhi National Old Age Pension (IGNOAPS)","ఇందిరాగాంధీ జాతీయ వృద్ధాప్య పెన్షన్ (IGNOAPS)"),RD,
   T("Elderly people from below-poverty-line families","దారిద్ర్యరేఖకు దిగువన ఉన్న కుటుంబాల వృద్ధులు"),
   T("Age 60 or more and family below the poverty line (BPL).","వయస్సు 60 లేదా ఎక్కువ, కుటుంబం దారిద్ర్యరేఖకు దిగువన (BPL) ఉండాలి."),
   T("Central share: Rs 200 per month (age 60-79), Rs 500 per month (80+). States may add more.","కేంద్ర వాటా: నెలకు రూ. 200 (60-79 ఏళ్లు), రూ. 500 (80+). రాష్ట్రాలు అదనంగా ఇవ్వవచ్చు."),
   NODOC,NSAP_APPLY,NSAP_PROCESS,"https://nsap.nic.in/",[NSAP],{"min_age":60,"income":True}),
 S("ignwps","widow","IN",T("Indira Gandhi National Widow Pension (IGNWPS)","ఇందిరాగాంధీ జాతీయ వితంతు పెన్షన్ (IGNWPS)"),RD,
   T("Widows from below-poverty-line families","BPL కుటుంబాల వితంతువులు"),
   T("Widow aged 40 or more from a BPL family.","BPL కుటుంబానికి చెందిన 40 ఏళ్లు పైబడిన వితంతువు."),
   T("Central share: Rs 300 per month (40-79), Rs 500 per month (80+).","కేంద్ర వాటా: నెలకు రూ. 300 (40-79), రూ. 500 (80+)."),
   NODOC,NSAP_APPLY,NSAP_PROCESS,"https://nsap.nic.in/",[NSAP],{"min_age":40,"income":True,"extra":"widow"}),
 S("igndps","disability","IN",T("Indira Gandhi National Disability Pension (IGNDPS)","ఇందిరాగాంధీ జాతీయ దివ్యాంగుల పెన్షన్ (IGNDPS)"),RD,
   T("People with severe or multiple disabilities from BPL families","తీవ్ర లేదా బహుళ వైకల్యం ఉన్న BPL కుటుంబాల వారు"),
   T("Age 18 or more, severe or multiple disability, BPL family.","వయస్సు 18 లేదా ఎక్కువ, తీవ్ర లేదా బహుళ వైకల్యం, BPL కుటుంబం."),
   T("Central share: Rs 300 per month (18-79), Rs 500 per month (80+).","కేంద్ర వాటా: నెలకు రూ. 300 (18-79), రూ. 500 (80+)."),
   NODOC,NSAP_APPLY,NSAP_PROCESS,"https://nsap.nic.in/",[NSAP],{"min_age":18,"income":True,"extra":"severe_disability"}),
 S("annapurna","food","IN",T("Annapurna Scheme (free food grain for senior citizens)","అన్నపూర్ణ పథకం (వృద్ధులకు ఉచిత ఆహార ధాన్యాలు)"),RD,
   T("Senior citizens eligible for the old age pension but not getting it","వృద్ధాప్య పెన్షన్‌కు అర్హులై, పొందని వృద్ధులు"),
   T("Eligible under IGNOAPS but not receiving that pension.","IGNOAPS కింద అర్హత ఉండి ఆ పెన్షన్ పొందనివారు."),
   T("10 kg food grain per month, free.","నెలకు 10 కిలోల ఆహార ధాన్యాలు ఉచితం."),
   NODOC,NSAP_APPLY,NSAP_PROCESS,"https://nsap.nic.in/",[NSAP],{"min_age":60,"income":True,"extra":"no_oap"}),
 S("pmjay-70","health","IN",T("Ayushman Bharat PM-JAY for Senior Citizens 70+","ఆయుష్మాన్ భారత్ - 70 ఏళ్లు పైబడిన వృద్ధులకు"),
   T("National Health Authority, Government of India","జాతీయ ఆరోగ్య సంస్థ (NHA), భారత ప్రభుత్వం"),
   T("All citizens aged 70 or more","70 ఏళ్లు పైబడిన పౌరులందరూ"),
   T("Age 70 or more as per Aadhaar. No income limit. If you use another government health scheme such as CGHS, you must choose one.","ఆధార్ ప్రకారం వయస్సు 70 లేదా ఎక్కువ. ఆదాయ పరిమితి లేదు. CGHS వంటి వేరే ప్రభుత్వ ఆరోగ్య పథకం ఉంటే ఒకటి ఎంచుకోవాలి."),
   T("Free treatment up to Rs 5 lakh per year, shared among eligible seniors in a family.","సంవత్సరానికి రూ. 5 లక్షల వరకు ఉచిత చికిత్స (కుటుంబంలోని అర్హులైన వృద్ధులు పంచుకుంటారు)."),
   T("Aadhaar card (for eKYC).","ఆధార్ కార్డు (eKYC కోసం)."),
   T("Online at beneficiary.nha.gov.in or in the Ayushman App. A family member can help you.","beneficiary.nha.gov.in లేదా ఆయుష్మాన్ యాప్‌లో. కుటుంబ సభ్యుల సహాయం తీసుకోవచ్చు."),
   T("1. Open the website or app. 2. Complete Aadhaar eKYC. 3. Receive your Ayushman card.","1. వెబ్‌సైట్ లేదా యాప్ తెరవండి. 2. ఆధార్ eKYC పూర్తి చేయండి. 3. ఆయుష్మాన్ కార్డు పొందండి."),
   "https://beneficiary.nha.gov.in/",[NHA],{"min_age":70}),
 S("ntr-vaidya","health","AP",T("Dr. NTR Vaidya Seva (health cover)","డాక్టర్ ఎన్టీఆర్ వైద్య సేవ"),
   T("Dr. NTR Vaidya Seva Trust, Government of Andhra Pradesh","డాక్టర్ ఎన్టీఆర్ వైద్య సేవ ట్రస్ట్, ఆంధ్రప్రదేశ్ ప్రభుత్వం"),
   T("Poor families in Andhra Pradesh","ఆంధ్రప్రదేశ్ పేద కుటుంబాలు"),
   T("Below-poverty-line family with a white ration card linked to Aadhaar.","ఆధార్‌తో అనుసంధానమైన తెల్ల రేషన్ కార్డు గల BPL కుటుంబం."),
   T("Cashless treatment at network hospitals. The official page shows conflicting yearly limits (Rs 5 lakh and Rs 25 lakh), so please confirm the current limit.","నెట్‌వర్క్ ఆసుపత్రుల్లో నగదు రహిత చికిత్స. అధికారిక పేజీలో వార్షిక పరిమితి రెండు రకాలుగా (రూ. 5 లక్షలు, రూ. 25 లక్షలు) ఉంది, నిర్ధారించుకోండి."),
   T("White ration card and Aadhaar card.","తెల్ల రేషన్ కార్డు, ఆధార్ కార్డు."),
   T("Vaidya Mithra help desk at a network hospital, primary health centre or government hospital.","నెట్‌వర్క్ ఆసుపత్రి, ప్రాథమిక ఆరోగ్య కేంద్రం లేదా ప్రభుత్వ ఆసుపత్రిలోని వైద్య మిత్ర సహాయ కేంద్రం."),
   T("1. Visit the help desk with your cards. 2. The Vaidya Mithra guides your registration and treatment.","1. కార్డులతో సహాయ కేంద్రానికి వెళ్లండి. 2. వైద్య మిత్ర నమోదు, చికిత్సలో సహాయం చేస్తారు."),
   "https://drntrvaidyaseva.ap.gov.in/",[NTRVS],{"states":["AP"],"income":True}),
 S("nfsa","food","IN",T("National Food Security Act ration","జాతీయ ఆహార భద్రతా చట్టం రేషన్"),
   T("Department of Food and Public Distribution, Government of India","ఆహార మరియు ప్రజా పంపిణీ శాఖ, భారత ప్రభుత్వం"),
   T("Antyodaya and priority households","అంత్యోదయ మరియు ప్రాధాన్య కుటుంబాలు"),
   T("Your family must be identified as an Antyodaya (AAY) or priority household. Exact selection rules could not be verified.","మీ కుటుంబం అంత్యోదయ (AAY) లేదా ప్రాధాన్య కుటుంబంగా గుర్తించబడాలి. ఖచ్చితమైన ఎంపిక నియమాలు ధృవీకరించలేకపోయాం."),
   T("Antyodaya families: 35 kg grain per month. Priority households: 5 kg per person per month.","అంత్యోదయ కుటుంబాలకు నెలకు 35 కిలోలు. ప్రాధాన్య కుటుంబాలకు ఒక్కొక్కరికి 5 కిలోలు."),
   NODOC,T("Your village/ward secretariat or civil supplies office.","మీ గ్రామ/వార్డు సచివాలయం లేదా పౌర సరఫరాల కార్యాలయం."),
   T("The application process could not be verified from our sources.","దరఖాస్తు విధానం మా మూలాల నుండి ధృవీకరించలేకపోయాం."),
   "https://nfsa.gov.in/",[NFSA],{"income":True}),
]
(D/"schemes.json").write_text(json.dumps(schemes, ensure_ascii=False, indent=1), encoding="utf-8")
for s in schemes:
    body = "\n\n".join([f"{s['name']['en']} / {s['name']['te']}", f"Department: {s['department']['en']}"] +
        [f"{k.title()}: {s[k]['en']}\n{s[k]['te']}" for k in ("beneficiaries","eligibility","benefits","documents","where","process")])
    head = f"scheme_id: {s['id']}\nscheme_name: {s['name']['en']}\ndepartment: {s['department']['en']}\nsource_url: {s['sources'][0]}\nlast_updated: {V}\nkind: summary written from official pages (not a verbatim copy)\n---\n"
    (D/"sample_documents"/f"{s['id']}.txt").write_text(head+body+"\n", encoding="utf-8")
print(len(schemes))
