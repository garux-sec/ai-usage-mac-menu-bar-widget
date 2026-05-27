import json
import os

CONFIG_PATH = os.path.expanduser("~/.claude_widget_config.json")


def _load() -> dict:
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def _save(data: dict):
    with open(CONFIG_PATH, "w") as f:
        json.dump(data, f)
    os.chmod(CONFIG_PATH, 0o600)


def save_session(v: str):
    d = _load(); d["session_key"] = v; _save(d)

def load_session() -> str:
    return _load().get("session_key", "")

def save_org(v: str):
    d = _load(); d["org_id"] = v; _save(d)

def load_org() -> str:
    return _load().get("org_id", "")

def clear_credentials():
    _save({})
