from database import models
from routes.common import ApiError

async def listing(request):
    q = request.query_params.get("q", "").lower()
    cat = request.query_params.get("category", "")
    return [s for s in models.SCHEMES if (not cat or s["category"] == cat) and (not q or q in str(s).lower())]

async def one(request):
    s = models.BY_ID.get(request.path_params["scheme_id"])
    if not s: raise ApiError(404, "Scheme not found.")
    return s

ROUTES = [("GET", "/api/schemes", listing), ("GET", "/api/schemes/{scheme_id}", one)]
