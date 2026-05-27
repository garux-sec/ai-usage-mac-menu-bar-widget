import requests
from datetime import datetime, timezone

BASE_URL = "https://claude.ai"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json",
    "Referer": "https://claude.ai/",
    "Origin": "https://claude.ai",
}


def _get(path: str, session_key: str) -> dict | None:
    try:
        r = requests.get(
            f"{BASE_URL}{path}",
            headers=HEADERS,
            cookies={"sessionKey": session_key},
            timeout=10,
        )
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def get_account(session_key: str) -> dict | None:
    return _get("/api/account", session_key)


def get_pro_org_id(session_key: str) -> str | None:
    """Return the org uuid that has the claude_pro capability."""
    data = get_account(session_key)
    if not data:
        return None
    for m in data.get("memberships", []):
        org = m.get("organization", {})
        if "claude_pro" in org.get("capabilities", []):
            return org.get("uuid")
    return None


def get_user_display_name(session_key: str) -> str:
    data = get_account(session_key) or {}
    return data.get("display_name") or data.get("full_name") or "—"


def get_usage(session_key: str, org_id: str) -> dict | None:
    return _get(f"/api/organizations/{org_id}/usage", session_key)


def parse_usage(raw: dict) -> dict:
    """
    Returns:
      five_hour_pct   : float  (0-100)
      five_hour_reset : str    (local time string)
      seven_day_pct   : float  (0-100)
      seven_day_reset : str
      opus_pct        : float | None
      extra_used      : float | None   (USD)
      extra_limit     : float | None   (USD)
    """
    def fmt_reset(iso: str) -> str:
        try:
            dt = datetime.fromisoformat(iso).astimezone()
            now = datetime.now(timezone.utc).astimezone()
            diff = dt - now
            total_secs = diff.total_seconds()
            if total_secs < 0:
                return "Resetting…"
            hours = int(total_secs // 3600)
            mins  = int((total_secs % 3600) // 60)
            if hours >= 24:
                # Match web UI: "Resets Tue 1:00 AM"
                day  = dt.strftime("%a")
                h12  = int(dt.strftime("%I"))   # 1-12, no leading zero
                mn   = dt.strftime("%M")
                ampm = dt.strftime("%p")
                return f"Resets {day} {h12}:{mn} {ampm}"
            if hours > 0:
                return f"Resets in {hours} hr {mins} min"
            return f"Resets in {mins} min"
        except Exception:
            return ""

    five = raw.get("five_hour") or {}
    seven = raw.get("seven_day") or {}
    opus = raw.get("seven_day_omelette") or {}
    extra = raw.get("extra_usage") or {}

    return {
        "five_hour_pct":   float(five.get("utilization") or 0),
        "five_hour_reset": fmt_reset(five.get("resets_at", "")),
        "seven_day_pct":   float(seven.get("utilization") or 0),
        "seven_day_reset": fmt_reset(seven.get("resets_at", "")),
        "opus_pct":        float(opus["utilization"]) if opus.get("utilization") is not None else None,
        "opus_reset":      fmt_reset(opus.get("resets_at", "")) if opus.get("utilization") is not None else "",
        "extra_used":      float(extra.get("used_credits") or 0) if extra else None,
        "extra_limit":     float(extra.get("monthly_limit") or 0) if extra else None,
    }
