#!/usr/bin/env python3
"""Debug script — probe known org endpoints for usage data."""

import requests
import json
import sys

BASE_URL = "https://claude.ai"
SESSION_KEY = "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"
ORG_ID = "4e030a83-61cd-414a-badb-cffd1abe2609"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json",
    "Referer": "https://claude.ai/",
    "Origin": "https://claude.ai",
}


def probe(path):
    print(f"\n=== {path} ===")
    r = requests.get(
        f"{BASE_URL}{path}",
        headers=HEADERS,
        cookies={"sessionKey": SESSION_KEY},
        timeout=10,
    )
    print(f"Status: {r.status_code}")
    try:
        print(json.dumps(r.json(), indent=2, default=str))
    except Exception:
        print(r.text[:400])


paths = [
    f"/api/organizations/{ORG_ID}/rate_limits",
    f"/api/organizations/{ORG_ID}/usage",
    f"/api/organizations/{ORG_ID}/entitlements",
    f"/api/organizations/{ORG_ID}/limits",
    f"/api/organizations/{ORG_ID}/subscription",
    f"/api/organizations/{ORG_ID}",
    "/api/rate_limits",
    "/api/usage",
]

for p in paths:
    probe(p)
