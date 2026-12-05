"""Scheme catalogue and small JSON persistence helpers."""
import json, threading
import config
SCHEMES = json.loads((config.DATA / "schemes.json").read_text(encoding="utf-8"))
BY_ID = {s["id"]: s for s in SCHEMES}
_lock = threading.RLock()

def load(name, default):
    f = config.RUNTIME / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default

def save(name, value):
    with _lock:
        tmp = config.RUNTIME / (name + ".tmp")
        tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        tmp.replace(config.RUNTIME / name)

def update(name, default, fn):
    with _lock:
        v = load(name, default); out = fn(v); save(name, v); return out
