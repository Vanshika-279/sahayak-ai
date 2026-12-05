"""SIMULATED pension status. Kept apart from the RAG system.
To connect an authorised government API later, implement PensionProvider (with consent, authentication and audit)."""
from typing import Protocol
import json, config
from routes.common import ApiError

class PensionProvider(Protocol):
    def get_status(self, reference: str) -> dict | None: ...

class SyntheticProvider:
    def __init__(self):
        self.records = {r["reference"]: r for r in json.loads((config.DATA / "demo_pension.json").read_text(encoding="utf-8"))}
    def get_status(self, reference): return self.records.get(reference.upper())

provider: PensionProvider = SyntheticProvider()
NOTICE = {"simulated": True, "notice": "SIMULATED DEMO DATA — not a government record.", "notice_te": "ఇది నమూనా (డెమో) సమాచారం — ప్రభుత్వ రికార్డు కాదు."}

async def listing(request): return {**NOTICE, "records": list(provider.records.values())}

async def status(request):
    r = provider.get_status(request.path_params["reference"])
    if not r: raise ApiError(404, "No demo record with that reference.")
    return {**NOTICE, "record": r}

ROUTES = [("GET", "/api/demo/pension", listing), ("GET", "/api/demo/pension/{reference}", status)]
