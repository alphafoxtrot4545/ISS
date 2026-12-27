"""The parts market: one set of prices for every team, changing once a year.

Each part has an index: 1.0 is its base price. At the start of a year every index moves part of the way back towards
1.0, rises with what the class bought last year, and drifts at random. Prices don't move during a year, so buying faster than another
team gains nothing.
"""
from __future__ import annotations

import random

from ..data.components import PARTS
from ..data.rules import MARKET_DEMAND, MARKET_DRIFT, MARKET_LIMIT, MARKET_MEMORY


class Market:
    def __init__(self, seed=None):
        self.rng = random.Random(None if seed is None else "market{}".format(seed))      # leaves the game's dice alone
        self.index = dict.fromkeys(PARTS, 1.0)
        self.bought = {}             # part -> units bought by all teams this year

    def record(self, part, qty):
        self.bought[part] = self.bought.get(part, 0) + qty

    def next_year(self, teams):
        """Set the new year's prices. teams = how many teams were buying."""
        limit = MARKET_LIMIT / 100
        for p, now in self.index.items():
            demand = MARKET_DEMAND * self.bought.get(p, 0) / max(1, teams)
            moved = (now - 1) * MARKET_MEMORY + (demand + self.rng.gauss(0, MARKET_DRIFT)) / 100
            self.index[p] = 1 + max(-limit, min(limit, moved))
        self.bought = {}
