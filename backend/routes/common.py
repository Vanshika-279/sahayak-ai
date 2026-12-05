"""Framework-neutral request helpers (FastAPI is built on Starlette, so both work)."""
import hmac
import config

class ApiError(Exception):
    def __init__(self, status, message): self.status, self.message = status, message

def require_admin(request):
    if config.ADMIN_TOKEN:
        if not hmac.compare_digest(request.headers.get("x-admin-token", "").encode(), config.ADMIN_TOKEN.encode()):
            raise ApiError(401, "Admin token is missing or wrong.")
    else:
        host = request.client.host if request.client else ""
        origin = request.headers.get("origin")
        if host not in ("127.0.0.1", "::1", "testclient") or (origin and origin not in config.CORS_ORIGINS and "//localhost" not in origin and "//127.0.0.1" not in origin):
            raise ApiError(401, "Set ADMIN_TOKEN to use admin features from another computer.")

async def body(request):
    try: data = await request.json()
    except Exception: raise ApiError(400, "Invalid JSON.")
    if not isinstance(data, dict): raise ApiError(400, "Expected a JSON object.")
    return data

async def upload(request, field):
    if int(request.headers.get("content-length") or 0) > config.MAX_UPLOAD + 100_000: raise ApiError(413, "File too large.")
    form = await request.form()
    f = form.get(field)
    if not hasattr(f, "read"): raise ApiError(400, f"Missing file field '{field}'.")
    data = await f.read()
    if not data or len(data) > config.MAX_UPLOAD: raise ApiError(413, "File is empty or too large.")
    return data, form
