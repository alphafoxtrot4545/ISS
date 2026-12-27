"""State of one team and its CEO."""
from __future__ import annotations

from ..data.boardroom_cards import BOARDROOM_CARDS
from ..data.components import MODULES, PARTS
from ..data.launch_sites import FIRST_SITE
from ..data.rules import BUDGET_MIN_PRICE, ROLE_NAMES, ROLES, SUPPLIERS
from .formatting import tenths

LOG_LIMIT = 200


class Team:
    def __init__(self, name, rng, market):
        self.name = name
        self.market = market         # shared by every team
        self.ai_only = False         # a debug-mode rival: AI players carry on with nobody online
        self.members = []            # player names in join order
        self.roles = dict.fromkeys(ROLES)    # role -> player name; None = open in the lobby, AI during play
        # program
        self.credits = 0
        self.inventory = {}
        self.assembled = set()       # module indexes assembled but not yet launched
        self.stage = 0               # modules launched
        self.sites = [FIRST_SITE]    # launch sites; each gives 1 launch a year
        self.last_launch = None      # the latest launch and how it went, for the team's pop-up
        self.used_sites = set()      # sites that have launched this year
        self.grounded = False        # flights are restricted this year, so a new site can't launch until next year
        self.launches_allowed = 0
        self.launches_left = 0
        self.budget = 0
        self.roll = 0                # this year's budget die
        self.part_delay = {}         # part -> extra years of delay from event cards
        self.part_cost_mod = 0
        self.price_history = []      # {part: price} for each finished year
        self.part_cost_mult = {}     # part -> lasting price multiplier from boardroom cards
        self.launch_cost_mod = 0
        self.year_fail = 0
        self.defect = 0
        self.next_budget_mod = 0
        self.next_launch_mod = 0
        # factory (see factory.py)
        self.build = None            # the module on the factory floor
        self.build_seconds = {}      # module -> time spent on the current unit
        self.module_risk = {}        # assembled module -> hidden launch risk (%); never show this to the team
        self.builds = []             # finished builds, for scores and the final report
        self.rebated = set()         # modules that have earned the fast-build rebate
        # engineering
        self.reputation = 0
        self.inspected = {}          # assembled module -> {"fit": risk, "parts": risk} found
        self.signed = []             # deals the engineer signed that could still become a scandal
        self.faults_credited = set() # modules whose first fault has already earned reputation
        # finance (who made each part is hidden: only the Finance Director may see it)
        self.special = {"budget": {}, "premium": {}}      # supplier -> {part: how many in stock}; the rest are standard
        self.special_in = {}         # module being built or assembled -> the same, for the parts in it
        self.list_total = 0          # what every part bought would have cost at list price...
        self.paid_total = 0          # ...and what was paid
        self.investments = []        # first paying year of each investment
        self.income_earned = 0
        self.funding = "start"       # where this year's budget came from: "start", "roll" or "steady"
        # AI players (see bots.py)
        self.bot_ready = {}          # role -> time of its next move
        self.bot_checked = None
        self.bot_held = 0
        self.bot_held_year = None
        # progress
        self.choices = {}            # decisions made this year (see todo.py)
        self.done = set()            # players who are done with this year
        self.finished = False
        self.finish_year = None
        self.finish_time = None
        self.rank = None
        self.row = None              # the current year's worksheet row
        self.year_rows = []          # closed worksheet rows
        self.log = []
        self.chat = []
        self.events_seen = []
        # CEO
        self.wealth = 0.0
        self.ceo_moves = {"embezzled": 0, "donated": 0, "sabotage": {}}
        self.sabotaged = 0           # credits other CEOs cut from the budget now being paid
        self.breakdown = {"salary": 0.0, "launch bonuses": 0.0, "completion bonus": 0.0, "reputation": 0.0,
                          "legal perks": 0.0, "boardroom deals": 0.0, "fines & clawbacks": 0.0}
        self.integrity = 0
        self.exposure = 0
        self.ill_gotten = 0.0
        self.scandals = 0
        self.last_shady = None
        self.pending = None          # the boardroom card waiting for a decision, or (with "proposal") for the engineer's signature
        self.orders = []             # what the CEO has set in motion for next year (see orders.py)
        self.last_result = None
        self.years_without_board = 0     # years in a row with no boardroom card
        self.decisions = []
        # decks
        self._board_deck = []
        self._rng = rng

    # roles --------------------------------------------------------------------
    @property
    def ceo(self):
        return self.roles["ceo"]

    def label(self, role):
        """The player's name, or for example "AI CEO"."""
        return self.roles[role] or "AI " + ROLE_NAMES[role]

    # decks --------------------------------------------------------------------
    def draw_board(self):
        if not self._board_deck:
            self._board_deck = list(range(len(BOARDROOM_CARDS)))
            self._rng.shuffle(self._board_deck)
        return self._board_deck.pop()

    # prices and availability ----------------------------------------------------
    def part_avail_year(self, part):
        return PARTS[part][4] + self.part_delay.get(part, 0)

    def list_price(self, part):
        """The base price: before the market and this year's event card, after lasting boardroom effects."""
        return max(1, round(PARTS[part][3] * self.part_cost_mult.get(part, 1)))

    def part_cost(self, part, supplier="standard"):
        cost = self.list_price(part) * self.market.index[part]
        if self.part_cost_mod > 0:
            cost += self.part_cost_mod
        elif self.part_cost_mod < 0:
            cost = min(cost, max(1, cost + self.part_cost_mod))        # an event can't push a price below 1
        cost = tenths(cost)
        extra = SUPPLIERS[supplier]["price"]
        if extra < 0:
            return tenths(max(1, cost + extra)) if self.sold_by(part, supplier) else cost
        return tenths(cost + extra)

    def sold_by(self, part, supplier):
        """The budget supplier has no cheap parts; those come from the standard one instead."""
        return SUPPLIERS[supplier]["price"] >= 0 or self.part_cost(part) >= BUDGET_MIN_PRICE

    def launch_cost(self, idx):
        return max(1, MODULES[idx]["cost"] + self.launch_cost_mod)

    # parts ----------------------------------------------------------------------
    def missing_parts(self, idx):
        short = {p: n - self.inventory.get(p, 0) for p, n in MODULES[idx]["parts"].items()}
        return {p: n for p, n in short.items() if n > 0}

    def take_parts(self, idx):
        """Move a module's parts from stock to the factory floor, the riskiest first."""
        used = self.special_in[idx] = {"budget": {}, "premium": {}}
        for p, n in MODULES[idx]["parts"].items():
            standard = self.inventory.get(p, 0) - sum(stock.get(p, 0) for stock in self.special.values())
            self._add_stock(self.inventory, p, -n)
            budget = min(n, self.special["budget"].get(p, 0))
            for supplier, count in (("budget", budget), ("premium", max(0, n - budget - standard))):
                self._add_stock(self.special[supplier], p, -count)
                self._add_stock(used[supplier], p, count)

    def return_parts(self, idx, scrap_budget=False):
        """Put a module's parts back in stock. Returns how many budget parts were scrapped instead."""
        used = self.special_in.pop(idx, {"budget": {}, "premium": {}})
        for p, n in MODULES[idx]["parts"].items():
            self._add_stock(self.inventory, p, n - (used["budget"].get(p, 0) if scrap_budget else 0))
            for supplier in used:
                if supplier != "budget" or not scrap_budget:
                    self._add_stock(self.special[supplier], p, used[supplier].get(p, 0))
        return sum(used["budget"].values()) if scrap_budget else 0

    @staticmethod
    def _add_stock(stock, part, n):
        stock[part] = stock.get(part, 0) + n
        if not stock[part]:
            del stock[part]

    def parts_from(self, idx):
        """Supplier -> number of parts in a module that is being built or assembled."""
        used = {supplier: sum(parts.values()) for supplier, parts in self.special_in.get(idx, {}).items()}
        return {**used, "standard": sum(MODULES[idx]["parts"].values()) - sum(used.values())}

    def parts_risk(self, idx):
        """Launch risk (%) from the parts in a module. Only the Finance Director knows it without an inspection."""
        return tenths(sum(SUPPLIERS[supplier]["risk"] * n for supplier, n in self.parts_from(idx).items()))

    def hidden_risk(self, idx):
        """All launch risk (%) in an assembled module: its build and its parts."""
        return tenths(self.module_risk.get(idx, 0) + self.parts_risk(idx))

    # bookkeeping ----------------------------------------------------------------
    def add_log(self, year, text):
        self.log.append("[Y{}] {}".format(year, text))
        self.log = self.log[-LOG_LIMIT:]

    def spend(self, cost):
        self.credits = tenths(self.credits - cost)
        self.row["spent"] = tenths(self.row["spent"] + cost)

    def adjust_credits(self, delta):
        """Change credits from an event or decision (never below 0) and record it in the worksheet."""
        new = tenths(max(0, self.credits + delta))
        actual = new - self.credits
        self.credits = new
        if self.row is not None:
            self.row["adj"] = tenths(self.row["adj"] + actual)

    def change_wealth(self, amount, category):
        self.wealth += amount
        self.breakdown[category] = self.breakdown.get(category, 0.0) + amount

    def close_year_row(self):
        if self.row is None:
            return
        self.row["end"] = self.credits
        self.price_history.append({p: self.part_cost(p) for p in PARTS})
        self.row["stage"] = self.stage
        self.year_rows.append(self.row)
        self.row = None

    def worksheet_rows(self):
        """Closed years plus the year in progress."""
        current = [dict(self.row, end=self.credits, stage=self.stage)] if self.row else []
        return self.year_rows + current
