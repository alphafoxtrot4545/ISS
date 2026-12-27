"""The game: lobby, year cycle and change notification.

Threading: every public method takes `lock` itself. Code in actions.py and boardroom.py runs with the lock
already held, as do the methods marked "lock held". Readers block in wait_change() until changed() is called.
"""
from __future__ import annotations

import random
import threading
import time

from ..data.event_cards import EVENT_CARDS, event_tone
from ..data.launch_sites import LAUNCH_SITES, WEATHER
from ..data.rules import (AI_DELAY_SECONDS, BUDGET_TABLE, CEO_COMPLETION_BONUS, CEO_REPUTATION_PER_INTEGRITY, CEO_SALARY_PER_YEAR,
                          DEFAULT_MAX_YEARS, MAX_SESSIONS, MAX_TEAM_SIZE, MAX_TEAMS, ONLINE_GRACE, ROLE_NAMES, ROLES,
                          STEADY_BUDGET, STARTING_CREDITS, YEARS_AFTER_FIRST)
from . import actions, boardroom, bots, ceo, factory, finance, orders, reports
from .events import apply_event
from .market import Market
from .formatting import money, tenths
from .session import Session
from .team import Team
from .todo import todo

NEWS_LIMIT = 200
CHAT_LIMIT = 200

# Actions that change nothing outside the team, so other teams' pages needn't be updated
TEAM_ONLY = {"chat", "place", "restart"}


def _clean_name(text):
    return " ".join((text or "").split())[:24]


class Game:
    def __init__(self, seed=None, timer=0, max_years=DEFAULT_MAX_YEARS, years_after_first=YEARS_AFTER_FIRST, version=0, results_dir=None, clock=time.time):
        self.lock = threading.RLock()
        self.cond = threading.Condition()
        self.version = version
        self.team_versions = {}       # team name -> version of changes only that team can see
        self.clock = clock            # seconds; replaceable for tests and simulations
        self.rng = random.Random(seed)
        self.market = Market(seed)    # part prices
        self.teams = {}               # team name -> Team
        self.sessions = {}            # token -> Session
        self.phase = "lobby"          # lobby -> playing -> over
        self.year = 0
        self.year_started = 0.0
        self.timer = timer            # seconds per year; 0 = the year ends when every player is done
        self.max_years = max_years
        self.years_after_first = years_after_first
        self.event = None             # this year's event card, the same for every team
        self.weather = {}             # launch site -> this year's entry in WEATHER, the same for every team
        self._event_deck = []
        self.news = []
        self.instructor_log = []
        self.final_report = None
        self.results_dir = results_dir    # where to save the final report; None = don't save
        self.report_path = None

    # ---------------------------------------------------------------- utilities
    def add_news(self, text):
        stamp = "Y{}".format(self.year) if self.year else "Lobby"
        self.news.append("[{}] {}".format(stamp, text))
        self.news = self.news[-NEWS_LIMIT:]

    def ilog(self, text):
        self.instructor_log.append("[Y{}] {}".format(self.year, text))

    def online_members(self, team):
        names = {s.player for s in self.sessions.values() if s.team == team.name and s.online()}
        return [m for m in team.members if m in names]

    def is_online(self, team, player):
        return player is not None and player in self.online_members(team)

    def last_year(self):
        """The game ends after this year at the latest: sooner once a team has finished."""
        finishes = [t.finish_year for t in self.teams.values() if t.finished]
        if not finishes or not self.years_after_first:
            return self.max_years
        return min(self.max_years, min(finishes) + self.years_after_first)

    def timer_left(self):
        if self.phase != "playing" or not self.timer:
            return None
        return max(0, int(self.timer - (time.time() - self.year_started)))

    # ------------------------------------------------------- change notification
    def changed(self, team=None):
        """Wake waiting pages: everyone's, or just one team's when nobody else can see the change."""
        with self.cond:
            if team is None:
                self.version += 1
            else:
                self.team_versions[team.name] = self.team_versions.get(team.name, 0) + 1
            self.cond.notify_all()

    def wait_change(self, last, team_name=None, timeout=15):
        """Block until something changes for this team (or for everyone) and return the new version key."""
        def key():
            return self.version, self.team_versions.get(team_name, 0)
        with self.cond:
            self.cond.wait_for(lambda: key() != last, timeout)
            return key()

    # ------------------------------------------------------------------ players
    def join(self, name, team_name):
        """Returns (session, error)."""
        name, team_name = _clean_name(name), _clean_name(team_name)
        if not name or not team_name:
            return None, "Please enter both your name and a team name."
        with self.lock:
            if len(self.sessions) >= MAX_SESSIONS:
                return None, "The game is full."
            team = next((t for t in self.teams.values() if t.name.lower() == team_name.lower()), None)
            if team is None:
                team, err = self._create_team(team_name)
                if err:
                    return None, err
            existing = next((m for m in team.members if m.lower() == name.lower()), None)
            if existing:
                name = existing
                old = next((s for s in self.sessions.values() if s.team == team.name and s.player == name), None)
                if old and old.online():
                    return None, "{} is already playing on team {}. If that's you on another device, close " \
                                 "that page and try again in {} seconds.".format(name, team.name, ONLINE_GRACE)
                if old:
                    old.touch()
                    team.add_log(self.year, "{} reconnected.".format(name))
                    return old, None
            else:
                if len(team.members) >= MAX_TEAM_SIZE:
                    return None, "Team {} is full ({} players max).".format(team.name, MAX_TEAM_SIZE)
                team.members.append(name)
                team.add_log(self.year, "{} joined the team.".format(name))
            sess = Session(name, team.name)
            self.sessions[sess.token] = sess
        self.changed()
        return sess, None

    def _create_team(self, team_name):
        """Returns (team, error). Lock held."""
        if len(self.teams) >= MAX_TEAMS:
            return None, "There are already {} teams. Please join an existing team.".format(MAX_TEAMS)
        if self.phase != "lobby":
            names = ", ".join(self.teams)
            return None, "The game has already started, so new teams can't form. Join an existing " \
                         "team{}".format(": " + names if names else ".")
        team = Team(team_name, random.Random(self.rng.random()), self.market)
        self.teams[team.name] = team
        self.add_news("Team {} was formed.".format(team.name))
        return team, None

    def add_ai_team(self, name):
        """Debug mode: a rival with no people on it. It never holds up the year."""
        with self.lock:
            team, _ = self._create_team(name)
            team.ai_only = True

    def set_role(self, team_name, role, player):
        """Instructor: give a role to a player, or to the AI if player is empty. Work in progress moves with the
        role. Returns an error message or None."""
        with self.lock:
            team = self.teams.get(team_name)
            if not team or role not in ROLES or (player and player not in team.members):
                return "Unknown team, role or player."
            team.roles[role] = player or None
            team.add_log(self.year, "The instructor made {} the {}.".format(
                player or ("the AI" if self.phase == "playing" else "nobody"), ROLE_NAMES[role]))
            self.check_year_complete()       # the role may have left the last player who wasn't done
        self.changed()
        return None

    def _choose_role(self, team, player, kind, role):
        """Lobby only: claim an open role or give one up. Lock held."""
        if self.phase != "lobby":
            return "Roles are fixed once the game starts. Your instructor can change them."
        if role not in ROLES:
            return "Unknown role."
        if kind == "claim_role":
            if team.roles[role] not in (None, player):
                return "{} is already the {}.".format(team.roles[role], ROLE_NAMES[role])
            team.roles[role] = player
        elif team.roles[role] == player:
            team.roles[role] = None
        return None

    def reap(self):
        """Mark players offline after the grace period; in the lobby, free their slot."""
        changed = False
        with self.lock:
            for sess in list(self.sessions.values()):
                online = sess.online()
                if online == sess.was_online:
                    continue
                sess.was_online = online
                changed = True
                team = self.teams.get(sess.team)
                if online or team is None:
                    continue
                if self.phase == "lobby":
                    self._leave_lobby(sess, team)
                else:
                    team.add_log(self.year, "{} went offline.".format(sess.player))
                    self.check_year_complete()
        if changed:
            self.changed()

    def _leave_lobby(self, sess, team):
        del self.sessions[sess.token]
        if sess.player in team.members:
            team.members.remove(sess.player)
        for role, holder in team.roles.items():
            if holder == sess.player:
                team.roles[role] = None
        team.add_log(self.year, "{} left.".format(sess.player))
        if not team.members:
            del self.teams[team.name]
            self.add_news("Team {} disbanded.".format(team.name))

    def act(self, sess, msg):
        """Apply a player action. Returns an error message or None."""
        kind = msg.get("type") if isinstance(msg.get("type"), str) else None
        sess.touch()
        with self.lock:
            team = self.teams.get(sess.team)
            if team is None:
                return "Your team no longer exists. Reload the page and join again."
            err = None
            if kind == "chat":
                text = " ".join(str(msg.get("text", "")).split())[:300]
                if text:
                    team.chat.append("{}: {}".format(sess.player, text))
                    team.chat = team.chat[-CHAT_LIMIT:]
            elif kind in ("claim_role", "release_role"):
                err = self._choose_role(team, sess.player, kind, msg.get("role"))
            elif self.phase != "playing":
                err = "The game hasn't started yet." if self.phase == "lobby" else "The game is over."
            elif team.finished:
                err = "Your station is complete! Watch the other teams finish."
            else:
                factory.sync_clock(self, team)
                try:
                    err = actions.perform(self, team, sess.player, kind, msg)
                except (TypeError, ValueError):
                    err = "Invalid request."
                factory.sync_clock(self, team)
                self._reopen(team)
            shipped = kind == "place" and team.build is None
        self.changed(team if kind in TEAM_ONLY and not shipped else None)
        return err

    # ------------------------------------------------------- instructor controls
    def start(self):
        with self.lock:
            if self.phase != "lobby":
                return "Game already started."
            if not self.teams:
                return "No teams have joined yet."
            self.phase = "playing"
            self.year = 0
            self.add_news("THE RACE IS ON! {} teams are competing to build the ISS.".format(len(self.teams)))
            for t in self.teams.values():
                ai = [ROLE_NAMES[r] for r in ROLES if not t.roles[r]]
                if ai:
                    t.add_log(self.year, "AI players take the open roles: {}.".format(", ".join(ai)))
            self._begin_year()
        self.changed()
        return None

    def update_settings(self, timer, max_years, years_after_first):
        with self.lock:
            self.timer = timer
            self.max_years = max_years
            self.years_after_first = years_after_first
            if self.phase == "playing":
                self.year_started = time.time()
        self.changed()

    def force_end_year(self):
        with self.lock:
            if self.phase != "playing":
                return "Game is not running."
            self.add_news("The instructor ended Year {}.".format(self.year))
            self._end_year("instructor")
        self.changed()
        return None

    def end_game(self):
        with self.lock:
            if self.phase == "over":
                return
            if self.phase == "playing":
                for t in self.teams.values():
                    if not t.finished:
                        boardroom.resolve_by_default(self, t)
                        t.close_year_row()
            self.add_news("The instructor ended the game.")
            self._finish_game()
        self.changed()

    def tick(self):
        """Call about once a second: offline players, the year timer, factory clocks and AI players."""
        self.reap()
        with self.lock:
            fire = self.phase == "playing" and self.timer and time.time() - self.year_started >= self.timer
            if fire:
                self.add_news("Time's up for Year {}!".format(self.year))
                self._end_year("timer")
            if self.phase == "playing":
                for t in list(self.teams.values()):
                    factory.sync_clock(self, t)
                    if bots.step(self, t):
                        fire = True
                        factory.sync_clock(self, t)
                        self._reopen(t)
                    if self.phase != "playing":
                        break
        if fire:
            self.changed()

    # ------------------------------------------------------ year cycle (lock held)
    def _begin_year(self):
        self.year += 1
        self.year_started = time.time()
        self.event, eff = None, {}
        if self.year > 1:
            self.market.next_year(sum(not t.finished for t in self.teams.values()))
            title, text, eff, _ = self._draw_event()
            self.event = {"title": title, "text": text, "tone": event_tone(eff)}
            self.add_news("GLOBAL EVENT for every team - {}: {}".format(title, text))
        self.weather = {site: self.rng.choices(WEATHER, [w["chance"] for w in WEATHER])[0] for site in LAUNCH_SITES}
        ceo.strike(self)
        for t in self.teams.values():
            if not t.finished:
                self._begin_team_year(t, eff)

    def _draw_event(self):
        if not self._event_deck:
            self._event_deck = [c for c in EVENT_CARDS for _ in range(c[3])]
            self.rng.shuffle(self._event_deck)
        return self._event_deck.pop()

    def _begin_team_year(self, t, event_effects):
        y = self.year
        t.roll = self.rng.randint(1, 6)
        t.grounded, t.used_sites = False, set()
        launches = max(0, len(t.sites) + t.next_launch_mod)
        # if the year was cut short before the Finance Director chose, the dice are rolled
        t.funding = "start" if y == 1 else "steady" if t.choices.get("budget") == "steady" else "roll"
        base = {"start": STARTING_CREDITS, "steady": STEADY_BUDGET, "roll": BUDGET_TABLE[t.roll]}[t.funding]
        budget = max(0, base + t.next_budget_mod - t.sabotaged)
        mods = []
        if t.next_launch_mod:
            mods.append("launches {:+d}".format(t.next_launch_mod))
        if t.next_budget_mod:
            mods.append("budget {:+d}".format(t.next_budget_mod))
        if t.sabotaged:
            mods.append("sabotage -{}".format(t.sabotaged))
        sabotaged, t.sabotaged = t.sabotaged, 0
        t.next_launch_mod = t.next_budget_mod = 0
        t.part_cost_mod = t.launch_cost_mod = 0
        t.year_fail = 0
        t.done, t.choices = set(), {}
        t.row = {"year": y, "start": t.credits, "budget": budget, "spent": 0, "adj": 0, "end": 0,
                 "allowed": launches, "made": 0, "parts": 0, "assembled": [], "stage": t.stage}
        t.credits = tenths(t.credits + budget)
        t.budget = budget
        t.launches_allowed = t.launches_left = launches
        t.add_log(y, "Year {} begins. {} launch site(s) -> {} launch(es); {} -> {} credits{}.".format(
            y, len(t.sites), launches, {"start": "starting funds", "steady": "steady funding", "roll": "budget roll {}".format(t.roll)}[t.funding], base,
            " (carried-over adjustments: {})".format(", ".join(mods)) if mods else ""))

        if sabotaged:
            t.add_log(y, "SABOTAGE! A rival CEO cut this year's budget by {} credit(s).".format(sabotaged))
        finance.pay_income(t, y)
        if self.event:
            t.events_seen.append((y, self.event["title"]))
            apply_event(t, event_effects, y)
            t.add_log(y, "GLOBAL EVENT - {}: {}".format(self.event["title"], self.event["text"]))
        t.row["allowed"] = t.launches_allowed

        orders.carry_out(self, t)
        boardroom.deal_card(self, t)
        t.bot_ready["ceo"] = self.clock() + AI_DELAY_SECONDS      # leave people time to read the card

    def _end_year(self, reason):
        """Close the current year for every active team, then start the next one."""
        for t in self.teams.values():
            if t.finished:
                continue
            bots.finish_boardroom(self, t)
            boardroom.resolve_by_default(self, t)
            t.close_year_row()
            t.change_wealth(CEO_SALARY_PER_YEAR, "salary")
            boardroom.check_scandal(self, t)
        self.ilog("Year {} closed ({}).".format(self.year, reason))
        if all(t.finished for t in self.teams.values()) or self.year >= self.last_year():
            self._finish_game()
            return
        self._begin_year()
        self.add_news("Year {} begins.".format(self.year))

    def waiting_for(self, team):
        """Online players on a team who still have to say they're done. Players without a role only count if nobody
        online has one."""
        online = self.online_members(team)
        return [m for m in ([m for m in online if m in team.roles.values()] or online) if m not in team.done]

    def _reopen(self, team):
        """A player who was done isn't any more when a teammate's move gives them something to decide."""
        team.done -= {m for m in team.done if todo(self, team, m)}

    def check_year_complete(self):
        """End the year once every online player on every active team is done.

        If nobody on any active team is online (for example the class Wi-Fi dropped), wait at the current year.
        """
        if self.phase != "playing":
            return
        active = [t for t in self.teams.values() if not t.finished]
        if not active:
            self._finish_game()
            return
        online = [t for t in active if self.online_members(t)]
        if online and not any(self.waiting_for(t) for t in online):
            self._end_year("all players done")

    def team_finished(self, t):
        t.finished = True
        t.finish_year = self.year
        t.finish_time = time.time()
        t.rank = sum(1 for x in self.teams.values() if x.finished)
        bonus = CEO_COMPLETION_BONUS[min(t.rank, len(CEO_COMPLETION_BONUS)) - 1]
        t.change_wealth(bonus, "completion bonus")
        boardroom.resolve_by_default(self, t)
        t.close_year_row()
        place = {1: "1st", 2: "2nd", 3: "3rd"}.get(t.rank, "{}th".format(t.rank))
        t.add_log(self.year, "STATION COMPLETE in year {}! Finished {}. CEO completion bonus: {}.".format(
            self.year, place, money(bonus)))
        self.add_news("*** Team {} COMPLETED THE ISS in Year {} - {} place! ***".format(t.name, self.year, place))
        if t.rank == 1 and self.last_year() > self.year and not all(x.finished for x in self.teams.values()):
            self.add_news("The other teams have until the end of Year {} to finish.".format(self.last_year()))
        self.check_year_complete()

    def _finish_game(self):
        self.phase = "over"
        for t in self.teams.values():
            rep = round(t.integrity * CEO_REPUTATION_PER_INTEGRITY, 1)
            if rep:
                t.change_wealth(rep, "reputation")
            t.wealth = max(0.0, round(t.wealth, 2))
        self.add_news("GAME OVER. Final results are posted.")
        self.final_report = reports.final_report(self)
        if self.results_dir:
            self.report_path = reports.save_report(self.final_report, self.results_dir)
