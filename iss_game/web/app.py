"""Application state shared by all requests: settings plus the current game."""
from __future__ import annotations

import secrets

from ..engine import Game


class App:
    def __init__(self, settings, game):
        self.settings = settings
        self.game = game              # replaced by new_game(); always read it fresh, don't cache it
        self.host_key = settings.host_key or secrets.token_urlsafe(9)
        self.student_url = ""
        self.debug_tokens = {}        # role -> its debug player's session token (see debug.py)

    def key_ok(self, given):
        return secrets.compare_digest(str(given or "").encode(), self.host_key.encode())

    def new_game(self):
        """Reset for the next class. Students' old pages return to the join screen."""
        old = self.game
        with old.lock:
            self.game = Game(timer=old.timer, max_years=old.max_years, years_after_first=old.years_after_first, results_dir=old.results_dir,
                             version=old.version + 1000)
        old.changed()                 # wake streams that are waiting on the old game
        self.game.changed()
