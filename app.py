#!/usr/bin/env python3
"""Claude AI Usage — macOS Menu Bar Widget."""

import rumps
import threading
import subprocess
import os
import sys
from datetime import datetime

import claude_api
import config

REFRESH_INTERVAL = 180
WARN_THRESHOLD   = 70
PID_FILE         = "/tmp/claude_widget.pid"
BAR_W            = 10


# ── Single-instance guard ──────────────────────────────────────────────────

def _already_running() -> bool:
    if not os.path.exists(PID_FILE):
        return False
    try:
        pid = int(open(PID_FILE).read().strip())
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, ValueError, OSError):
        return False

def _write_pid():
    open(PID_FILE, "w").write(str(os.getpid()))

def _remove_pid():
    try:
        os.remove(PID_FILE)
    except FileNotFoundError:
        pass


# ── Visual helpers ─────────────────────────────────────────────────────────

def _bar_pct(pct: float) -> str:
    """Bar + percentage — % always starts right after the last square."""
    filled = min(int(round(pct / 100 * BAR_W)), BAR_W)
    fill = "🟥" if pct >= 70 else "🟨" if pct >= 50 else "🟦"
    bar  = fill * filled + "⬜" * (BAR_W - filled)
    return f"  {bar}  {pct:.0f}% used"


def _label(text: str) -> str:
    return f"  {text}"


def _time_row(reset_str: str) -> str:
    return f"  {reset_str}" if reset_str else ""


def _title_str(five: float, seven: float, opus: float | None) -> str:
    dominant = max(five, seven, opus or 0)
    icon = "⚠️" if dominant >= WARN_THRESHOLD else "◉"
    return f"{icon} Claude {dominant:.0f}%"


# ── App ────────────────────────────────────────────────────────────────────

class ClaudeWidget(rumps.App):
    def __init__(self):
        super().__init__(name="Claude Widget", title="◉ Claude …", quit_button=None)

        self._session_key = config.load_session()
        self._org_id      = config.load_org()
        self._warned: dict[str, bool] = {"5h": False, "7d": False, "opus": False}

        # ── Plan header ───────────────────────────────────────────────────
        self._plan_title = rumps.MenuItem("  Plan usage limits   Pro")
        self._plan_title.set_callback(None)

        # ── Current session (5h) ──────────────────────────────────────────
        self._l5h = rumps.MenuItem(_label("Current session"))  # label
        self._b5h = rumps.MenuItem("")                          # bar + %
        self._t5h = rumps.MenuItem("")                          # reset time

        # ── Weekly limits ─────────────────────────────────────────────────
        self._wk_label = rumps.MenuItem(_label("Weekly limits"))

        self._l7d = rumps.MenuItem(_label("All models"))
        self._b7d = rumps.MenuItem("")
        self._t7d = rumps.MenuItem("")

        self._lop = rumps.MenuItem(_label("Claude Design"))
        self._bop = rumps.MenuItem("")
        self._top = rumps.MenuItem("")

        # ── Last updated ─────────────────────────────────────────────────
        self._last_upd = rumps.MenuItem("")

        for item in (self._plan_title,
                     self._l5h, self._b5h, self._t5h,
                     self._wk_label,
                     self._l7d, self._b7d, self._t7d,
                     self._lop, self._bop, self._top,
                     self._last_upd):
            item.set_callback(None)

        self._btn_refresh = rumps.MenuItem("↺  Refresh Now",        callback=self._manual_refresh)
        self._btn_setup   = rumps.MenuItem("⚙  Setup Cookie…",      callback=self._open_setup)
        self._btn_help    = rumps.MenuItem("？ How to get cookie?",  callback=self._show_help)
        self._btn_clear   = rumps.MenuItem("✕  Clear Credentials",   callback=self._clear_creds)
        self._btn_quit    = rumps.MenuItem("Quit",                   callback=self._quit)

        self.menu = [
            self._plan_title,
            None,
            self._l5h, self._b5h, self._t5h,
            None,
            self._wk_label,
            self._l7d, self._b7d, self._t7d,
            self._lop, self._bop, self._top,
            None,
            self._last_upd,
            None,
            self._btn_refresh,
            None,
            self._btn_setup,
            self._btn_help,
            self._btn_clear,
            None,
            self._btn_quit,
        ]

        if self._session_key:
            self._start_refresh()
        else:
            self.title    = "◉ Claude —"
            self._b5h.title = "  No credentials — open ⚙ Setup Cookie…"
            rumps.notification("Claude Widget", "Setup required",
                               "Open menu → ⚙ Setup Cookie…")

    # ── Quit ───────────────────────────────────────────────────────────────

    def _quit(self, _):
        _remove_pid()
        rumps.quit_application()

    # ── Setup ──────────────────────────────────────────────────────────────

    def _open_setup(self, _):
        w = rumps.Window(
            message=(
                "Paste your claude.ai  sessionKey  cookie value.\n\n"
                "Get it:  DevTools (⌘⌥I) → Application → Cookies\n"
                "         → claude.ai → sessionKey → copy Value"
            ),
            title="Claude Widget — Setup",
            default_text=self._session_key,
            ok="Save", cancel="Cancel",
            dimensions=(460, 40),
        )
        res = w.run()
        if res.clicked and res.text.strip():
            self._session_key = res.text.strip()
            self._org_id      = ""
            config.save_session(self._session_key)
            config.save_org("")
            self.title = "◉ Claude …"
            threading.Thread(target=self._fetch, daemon=True).start()

    def _show_help(self, _):
        script = (
            'tell application "System Events"\n'
            '  display dialog '
            '"How to get sessionKey:\\n\\n'
            "1. Open claude.ai in Chrome\\n"
            "2. Press ⌘⌥I → Application tab\\n"
            "3. Cookies → https://claude.ai\\n"
            '4. Find \\"sessionKey\\" → copy its Value" '
            'with title "Getting sessionKey" buttons {"OK"} default button "OK"\n'
            "end tell"
        )
        subprocess.run(["osascript", "-e", script])

    def _clear_creds(self, _):
        config.clear_credentials()
        self._session_key = ""
        self._org_id      = ""
        self.title        = "◉ Claude —"
        for item in (self._b5h, self._t5h, self._b7d, self._t7d,
                     self._bop, self._top, self._last_upd):
            item.title = ""
        self._b5h.title = "  No credentials"

    # ── Refresh ────────────────────────────────────────────────────────────

    def _start_refresh(self):
        threading.Thread(target=self._fetch, daemon=True).start()
        rumps.Timer(
            lambda _: threading.Thread(target=self._fetch, daemon=True).start(),
            REFRESH_INTERVAL,
        ).start()

    def _manual_refresh(self, _):
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        if not self._session_key:
            return
        self.title = "◉ Claude …"

        if not self._org_id:
            org_id = claude_api.get_pro_org_id(self._session_key)
            if not org_id:
                self._on_error("Auth failed — check cookie")
                return
            self._org_id = org_id
            config.save_org(org_id)

        raw = claude_api.get_usage(self._session_key, self._org_id)
        if raw is None:
            self._on_error("Failed to fetch usage")
            return

        self._render(claude_api.parse_usage(raw))

    def _on_error(self, msg: str):
        self.title      = "⚠️ Claude ✕"
        self._b5h.title = f"  {msg}"
        for item in (self._t5h, self._b7d, self._t7d,
                     self._bop, self._top, self._last_upd):
            item.title = ""

    # ── Render ─────────────────────────────────────────────────────────────

    def _render(self, u: dict):
        five  = u["five_hour_pct"]
        seven = u["seven_day_pct"]
        opus  = u["opus_pct"]

        self.title = _title_str(five, seven, opus)

        # Current session
        self._b5h.title = _bar_pct(five)
        self._t5h.title = _time_row(u["five_hour_reset"])

        # All models
        self._b7d.title = _bar_pct(seven)
        self._t7d.title = _time_row(u["seven_day_reset"])

        # Claude Design
        if opus is not None:
            self._lop.title = _label("Claude Design")
            self._bop.title = _bar_pct(opus)
            self._top.title = _time_row(u.get("opus_reset", ""))
        else:
            self._lop.title = ""
            self._bop.title = ""
            self._top.title = ""

        self._last_upd.title = f"  Last updated: {datetime.now().strftime('%H:%M')}"

        # Notifications
        self._maybe_warn("5h",   five,  "Current Session",       f"Used {five:.0f}% of current session")
        self._maybe_warn("7d",   seven, "Weekly — All Models",    f"Used {seven:.0f}% of weekly limit")
        if opus is not None:
            self._maybe_warn("opus", opus, "Weekly — Claude Design", f"Used {opus:.0f}% of Claude Design limit")

    def _maybe_warn(self, key: str, pct: float, title: str, msg: str):
        if pct >= WARN_THRESHOLD and not self._warned[key]:
            self._warned[key] = True
            rumps.notification(f"⚠️ Claude {pct:.0f}%", title, msg)
        elif pct < WARN_THRESHOLD:
            self._warned[key] = False


# ── Entry point ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if _already_running():
        print("Claude Widget already running.")
        sys.exit(0)
    _write_pid()
    try:
        ClaudeWidget().run()
    finally:
        _remove_pid()
