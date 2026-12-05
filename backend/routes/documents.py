import asyncio
from services import document_service as ds
from routes.common import ApiError, require_admin, body, upload

def _public(d): return {k: v for k, v in d.items() if k != "path"}

async def listing(request):
    require_admin(request); return [_public(d) for d in ds.list_documents()]

async def _add(*a, **k):
    try: return _public(await asyncio.to_thread(ds.add, *a, **k))
    except ValueError as e: raise ApiError(400, str(e))

async def add_url(request):
    require_admin(request); d = await body(request)
    return await _add("url", *(str(d.get(k, "")).strip() for k in ("source_url", "scheme_name", "department", "last_updated", "scheme_id")))

async def add_pdf(request):
    require_admin(request); data, f = await upload(request, "file")
    return await _add("pdf", *(str(f.get(k, "")).strip() for k in ("source_url", "scheme_name", "department", "last_updated", "scheme_id")), data=data)

async def reprocess(request):
    require_admin(request)
    doc = next((d for d in ds.list_documents() if d["id"] == request.path_params["doc_id"]), None)
    if not doc: raise ApiError(404, "Document not found.")
    return _public(await asyncio.to_thread(ds.ingest, doc))

async def remove(request):
    require_admin(request)
    if not ds.delete(request.path_params["doc_id"]): raise ApiError(404, "Document not found.")
    return {"deleted": True}

async def rebuild(request):
    require_admin(request); return [_public(d) for d in await asyncio.to_thread(ds.rebuild)]

ROUTES = [("GET", "/api/documents", listing), ("POST", "/api/documents/url", add_url), ("POST", "/api/documents/pdf", add_pdf),
          ("POST", "/api/documents/rebuild", rebuild), ("POST", "/api/documents/{doc_id}/process", reprocess),
          ("DELETE", "/api/documents/{doc_id}", remove)]
