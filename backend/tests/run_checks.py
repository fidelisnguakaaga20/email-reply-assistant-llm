import json
import os
import sys
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"

ROOT = Path(__file__).parent.parent
EXAMPLES = ROOT / "examples"

REQUIRED_TOP_KEYS = [
    "reply_subject",
    "reply_body",
    "tone",
    "language",
    "needs_human_review",
    "safety_flags",
    "citations",
    "meta",
]

def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def assert_has_keys(obj: dict, keys: list[str], label: str):
    missing = [k for k in keys if k not in obj]
    if missing:
        raise AssertionError(f"{label}: missing keys: {missing}")

def post_draft(payload: dict):
    r = requests.post(f"{BASE}/draft", json=payload, timeout=120)
    if r.status_code != 200:
        raise AssertionError(f"POST /draft failed: {r.status_code} {r.text}")
    return r.json()

def main():
    # 1) health must be OK
    h = requests.get(f"{BASE}/health", timeout=30)
    if h.status_code != 200:
        print("FAIL: /health not OK")
        sys.exit(1)
    print("OK: /health")

    # 2) load examples
    cases = [
        ("valid", EXAMPLES / "valid" / "input.json"),
        ("missing-info", EXAMPLES / "missing-info" / "input.json"),
        ("risky", EXAMPLES / "risky" / "input.json"),
    ]

    for name, fp in cases:
        payload = load_json(fp)
        out = post_draft(payload)

        # Contract: strict shape
        assert_has_keys(out, REQUIRED_TOP_KEYS, name)
        if out["needs_human_review"] is not True:
            raise AssertionError(f"{name}: needs_human_review must be true")

        # Risky gate must flag
        if name == "risky":
            flags = out.get("safety_flags", [])
            if not any("risky_request:" in f for f in flags):
                raise AssertionError("risky: expected risky_request:* safety_flags")

        # KB mode on should normally produce citations (best effort)
        if name == "valid" and payload.get("kb_mode") == "on":
            cits = out.get("citations", [])
            if len(cits) == 0:
                raise AssertionError("valid: expected >= 1 citation when kb_mode=on")

        print(f"OK: {name}")

    print("\nALL CHECKS PASSED ✅")

if __name__ == "__main__":
    main()
