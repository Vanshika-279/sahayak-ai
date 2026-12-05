"""Ingestion: extract -> clean -> chunk -> embed -> store. Only official government web sources."""
import io, re, time, uuid, shutil
from urllib.parse import urlparse, urljoin
import requests
import config
from database import models
from database.chroma_db import store

UPLOADS = config.RUNTIME / "uploads"; UPLOADS.mkdir(exist_ok=True)

def is_official(url):
    u = urlparse(url)
    h = (u.hostname or "").lower()
    return u.scheme == "https" and (h.endswith(".gov.in") or h.endswith(".nic.in") or h in ("gov.in", "nic.in")) and u.port in (None, 443)

def fetch(url):
    for _ in range(5):
        if not is_official(url): raise ValueError("Only https URLs on .gov.in or .nic.in are accepted.")
        r = requests.get(url, timeout=30, allow_redirects=False, stream=True, headers={"User-Agent": "SahayakAI/1.0"})
        if r.is_redirect: url = urljoin(url, r.headers["location"]); continue
        r.raise_for_status()
        data = b""
        for part in r.iter_content(65536):
            data += part
            if len(data) > config.MAX_UPLOAD: raise ValueError("File is larger than 10 MB.")
        return data, r.headers.get("content-type", "")
    raise ValueError("Too many redirects.")

def extract(data, kind):
    if data[:5] == b"%PDF-" or "pdf" in kind:
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
    text = data.decode("utf-8", errors="ignore")
    if "html" in kind or text.lstrip().lower().startswith(("<!doctype", "<html")):
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(text, "html.parser")
        for t in soup(["script", "style", "nav", "footer", "header"]): t.decompose()
        text = soup.get_text("\n")
    return text

def clean(text):
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()

def chunk(text, size=700, overlap=100):
    chunks, cur = [], ""
    for para in re.split(r"\n\n|(?<=[.।])\s+", text):
        if cur and len(cur) + len(para) > size:
            chunks.append(cur.strip()); cur = cur[-overlap:]
        cur += " " + para
        while len(cur) > size * 2:
            chunks.append(cur[:size].strip()); cur = cur[size - overlap:]
    if cur.strip(): chunks.append(cur.strip())
    return chunks

def list_documents(): return list(models.load("documents.json", {}).values())

def _record(doc):
    models.update("documents.json", {}, lambda d: d.__setitem__(doc["id"], doc))

def ingest(doc):
    """Process one registered document and record the outcome."""
    doc["status"], doc["error"] = "processing", None; _record(doc)
    try:
        if doc["type"] == "url":
            data, kind = fetch(doc["source_url"])
        else:
            data = open(doc["path"], "rb").read(); kind = doc["type"]
        text = extract(data, kind)
        if doc["type"] == "sample": text = text.split("---", 1)[1]
        text = clean(text)
        if len(text) < 80: raise ValueError("Could not extract readable text (scanned PDFs need OCR first).")
        parts = chunk(text)
        meta = {k: doc[k] or "" for k in ("source_url", "scheme_name", "department", "last_updated", "scheme_id")}
        store.delete(doc["id"])
        store.add([f"{doc['id']}-{i}" for i in range(len(parts))], parts, [{**meta, "doc_id": doc["id"]} for _ in parts])
        doc.update(status="ready", chunks=len(parts))
    except Exception as e:
        store.delete(doc["id"]); doc.update(status="failed", chunks=0, error=str(e)[:300])
    doc["ingested_at"] = time.strftime("%Y-%m-%d %H:%M"); _record(doc)
    return doc

def add(type_, source_url, scheme_name, department, last_updated, scheme_id="", data=None, doc_id=None):
    if not is_official(source_url): raise ValueError("An official https .gov.in or .nic.in source URL is required.")
    if not scheme_name or not department: raise ValueError("Scheme name and department are required.")
    doc = dict(id=doc_id or uuid.uuid4().hex[:12], type=type_, source_url=source_url, scheme_name=scheme_name,
               department=department, last_updated=last_updated or time.strftime("%Y-%m-%d"),
               scheme_id=scheme_id if scheme_id in models.BY_ID else "", path=None)
    if data is not None:
        if len(data) > config.MAX_UPLOAD or data[:5] != b"%PDF-": raise ValueError("Upload a PDF up to 10 MB.")
        p = UPLOADS / (doc["id"] + ".pdf"); p.write_bytes(data); doc["path"] = str(p)
    return ingest(doc)

def seed():
    for f in sorted((config.DATA / "sample_documents").glob("*.txt")):
        head = dict(l.split(": ", 1) for l in f.read_text(encoding="utf-8").split("---")[0].strip().splitlines())
        ingest(dict(id="seed-" + f.stem, type="sample", path=str(f), source_url=head["source_url"],
                    scheme_name=head["scheme_name"], department=head["department"],
                    last_updated=head["last_updated"], scheme_id=head["scheme_id"]))

def delete(doc_id):
    doc = models.update("documents.json", {}, lambda d: d.pop(doc_id, None))
    if not doc: return False
    store.delete(doc_id)
    if doc["type"] == "pdf" and doc.get("path"):
        from pathlib import Path; Path(doc["path"]).unlink(missing_ok=True)
    return True

def rebuild():
    docs = list_documents(); store.reset()
    return [ingest(d) for d in docs]

def ensure_seeded():
    if not models.load("documents.json", None): seed()
    elif not store.count(): rebuild()
