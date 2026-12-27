"""A player's connection to the game."""
from __future__ import annotations

import secrets
import time

from ..data.rules import ONLINE_GRACE


class Session:
    def __init__(self, player, team):
        self.token = secrets.token_urlsafe(12)
        self.player = player
        self.team = team             # team name
        self.streams = 0             # open live-update connections
        self.last_seen = time.time()
        self.was_online = True

    def touch(self):
        self.last_seen = time.time()

    def online(self):
        return self.streams > 0 or time.time() - self.last_seen < ONLINE_GRACE
