from __future__ import annotations
import httpx

BASE_URL = "http://localhost:8000"
TIMEOUT  = 5.0

def _get(path):
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as c:
        r = c.get(path); r.raise_for_status(); return r.json()

def _patch(path):
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as c:
        r = c.patch(path); r.raise_for_status(); return r.json()

def _put(path, payload):
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as c:
        r = c.put(path, json=payload); r.raise_for_status(); return r.json()

def fetch_flags(): return _get("/flags/")
def fetch_configs(): return _get("/configs/")
def toggle_flag(flag_id): return _patch(f"/flags/{flag_id}/toggle")
def update_rule(flag_id, rule_type, rule_value): return _put(f"/flags/{flag_id}/rule", {"rule_type": rule_type, "rule_value": rule_value})
def update_config(key, value, value_type): return _put(f"/configs/{key}", {"value": value, "value_type": value_type})
def health_check():
    try: _get("/health"); return True
    except: return False
