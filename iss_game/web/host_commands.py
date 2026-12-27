"""Instructor dashboard commands. Each handler takes (app, body) and returns an error message or None."""
from __future__ import annotations

from ..data.rules import DEFAULT_MAX_YEARS, YEARS_AFTER_FIRST


def run(app, body):
    cmd = body.get("cmd")
    handler = COMMANDS.get(cmd) if isinstance(cmd, str) else None
    err = handler(app, body) if handler else "Unknown command."
    return {"error": err} if err else {"ok": True}


def _settings(app, body):
    try:
        timer = max(0, min(3600, int(body.get("timer", 0))))
        max_years = max(1, min(500, int(body.get("max_years", DEFAULT_MAX_YEARS))))
        after = max(0, min(500, int(body.get("years_after_first", YEARS_AFTER_FIRST))))
    except (TypeError, ValueError):
        return "Settings must be whole numbers."
    return app.game.update_settings(timer, max_years, after)


COMMANDS = {
    "new_game": lambda app, body: app.new_game(),
    "settings": _settings,
    "start": lambda app, body: app.game.start(),
    "end_year": lambda app, body: app.game.force_end_year(),
    "end_game": lambda app, body: app.game.end_game(),
    "set_role": lambda app, body: app.game.set_role(str(body.get("team", "")), str(body.get("role", "")),
                                                    str(body.get("player") or "")),
}
