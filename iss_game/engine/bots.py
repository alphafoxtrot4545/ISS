"""Scripted AI players. They fill empty roles and cover for players who are offline.

They make ordinary moves through actions.run(), one at a time with a pause between, and aim to be average.
"""
from __future__ import annotations

from ..data.blueprints import BLUEPRINTS
from ..data.boardroom_cards import BOARDROOM_CARDS
from ..data.components import MODULES, NUM_STAGES
from ..data.launch_sites import LAUNCH_SITES
from ..data.rules import (AI_BIG_MODULE, AI_CLEAN_CHANCE, AI_DELAY_SECONDS, AI_FIT_SPREAD, AI_INSPECT_CHANCE, AI_INVEST_UNTIL_YEAR, AI_LAUNCH_SITES,
                          AI_MISTAKE_CHANCE, AI_SIGN_CHANCE, AI_SUPPLIER_CHANCE, LAUNCH_SITE_COST, ROLES)
from . import actions, engineering, factory

HOLD_RISK = 25          # the AI engineer waits for risk to fade above this...
HOLD_YEARS = 2          # ...but not longer than this
SEND_BACK_RISK = 20     # hidden risk at which the AI engineer sends a module back
SLOPPY_RISK = 12        # build risk above which the AI factory considers starting over
MAX_RESTARTS = 3        # most times the AI factory starts one module over
LOOK_AHEAD = 2          # modules the AI finance director buys ahead of the next launch


def covers(game, team, role):
    """True when an AI is playing the role now. An offline human CEO isn't covered: the board decides at year end."""
    holder = team.roles[role]
    return holder is None or (role != "ceo" and not game.is_online(team, holder))


def step(game, team):
    """Let each AI on a team make at most one move. Returns True if anything happened. Lock held."""
    if team.finished or not (team.ai_only or game.online_members(team)):
        return False
    now, moved = game.clock(), False
    for role in ROLES:
        if team.finished or not covers(game, team, role) or now < team.bot_ready.get(role, 0):
            continue
        delay = _MOVES[role](game, team)
        if delay:
            team.bot_ready[role] = now + delay
            moved = True
    return moved


def finish_boardroom(game, team):
    """The year is about to end: AI players make the boardroom moves they hadn't got round to."""
    for role, move in (("ceo", _ceo), ("engineer", _engineer)):
        if team.pending and covers(game, team, role) and (role == "ceo") == ("proposal" not in team.pending):
            move(game, team)


def _do(game, team, role, kind, **msg):
    """Returns True if the move was accepted."""
    return actions.run(game, team, team.label(role), kind, msg) is None


# Each move returns the seconds until that AI's next move, or 0 if it did nothing.
def _ceo(game, team):
    if not team.pending or "proposal" in team.pending:
        return 0
    options = BOARDROOM_CARDS[team.pending["card"]]["options"]
    want_clean = game.rng.random() * 100 < AI_CLEAN_CHANCE
    choices = [i for i, o in enumerate(options) if _is_clean(o) == want_clean]
    pick = game.rng.choice(choices or range(len(options)))
    _do(game, team, "ceo", "decide", id=team.pending["id"], option=team.pending["order"].index(pick))
    return AI_DELAY_SECONDS


def _is_clean(option):
    eff = option.get("effects", {})
    return eff.get("exposure", 0) <= 0 and eff.get("integrity", 0) >= 0


def _factory(game, team):
    build = team.build
    if build is None:
        for idx in range(team.stage, NUM_STAGES):
            if idx not in team.assembled and not team.missing_parts(idx):
                return _pace(game, idx) if _do(game, team, "factory", "start_build", module=idx) else 0
        return 0
    idx = build["module"]
    if factory.is_done(build):
        sloppy = (factory.build_risk(build) > SLOPPY_RISK and build["restarts"] < MAX_RESTARTS
                  and game.rng.random() < 0.5)
        return _pace(game, idx) if _do(game, team, "factory", "restart" if sloppy else "ship") else 0
    slot = min(set(range(len(BLUEPRINTS[idx]))) - build["filled"].keys())
    right = BLUEPRINTS[idx][slot]["part"]
    wrong = [p for p in build["bin"] if p != right]
    part = game.rng.choice(wrong) if wrong and game.rng.random() * 100 < AI_MISTAKE_CHANCE else right
    before = len(build["filled"]) + build["mistakes"]
    _do(game, team, "factory", "place", slot=slot, part=part,
        dx=game.rng.gauss(0, AI_FIT_SPREAD), dy=game.rng.gauss(0, AI_FIT_SPREAD))
    return _pace(game, idx) if team.build is None or len(build["filled"]) + build["mistakes"] != before else 0


def _pace(game, idx):
    """Seconds per part that average out to par for the whole build."""
    return factory.par_seconds(idx) / len(BLUEPRINTS[idx]) * game.rng.uniform(0.6, 1.4)


def _engineer(game, team):
    if team.pending and "proposal" in team.pending:       # an AI covering for a player never signs in their name
        signs = team.roles["engineer"] is None and game.rng.random() * 100 < AI_SIGN_CHANCE
        return AI_DELAY_SECONDS if _do(game, team, "engineer", "review", id=team.pending["id"], sign=signs) else 0
    idx = team.stage
    if idx not in team.assembled:
        return 0
    if (team.roles["engineer"] is None and len(team.sites) < AI_LAUNCH_SITES and not team.grounded and not engineering.can_launch(team)
            and team.credits >= LAUNCH_SITE_COST + team.launch_cost(idx)):      # one is ready and all it lacks is a launch
        return AI_DELAY_SECONDS if _do(game, team, "engineer", "buy_site", site=game.rng.choice([s for s in LAUNCH_SITES if s not in team.sites])) else 0
    if team.bot_checked != (idx, len(team.builds)):       # decide once per build whether to inspect it
        team.bot_checked = (idx, len(team.builds))
        team.bot_held = 0
        if idx not in team.inspected and game.rng.random() * 100 < AI_INSPECT_CHANCE:
            if _do(game, team, "engineer", "inspect", module=idx):
                return AI_DELAY_SECONDS
    if engineering.fault_found(team, idx) >= SEND_BACK_RISK:
        return AI_DELAY_SECONDS if _do(game, team, "engineer", "send_back", module=idx) else 0
    risk = engineering.known_risk(team) + game.weather[engineering.open_sites(game, team)[0]]["risk"]
    if risk > HOLD_RISK and team.bot_held <= HOLD_YEARS:
        if team.bot_held_year != game.year:
            team.bot_held_year = game.year
            team.bot_held += 1
        if team.bot_held <= HOLD_YEARS:
            return 0
    return AI_DELAY_SECONDS if _do(game, team, "engineer", "launch", module=idx) else 0


def _finance(game, team):
    if not team.investments and game.year <= AI_INVEST_UNTIL_YEAR:      # save up for one early investment
        return AI_DELAY_SECONDS if _do(game, team, "finance", "invest") else 0
    # Buy the parts for the next few modules, keeping enough to launch what is already assembled.
    reserve = sum(team.launch_cost(i) for i in team.assembled if i <= team.stage + 1)
    stock = dict(team.inventory)
    for idx in range(team.stage, min(NUM_STAGES, team.stage + 1 + LOOK_AHEAD)):
        if idx in team.assembled or (team.build and team.build["module"] == idx):
            continue
        parts = MODULES[idx]["parts"]
        chances = AI_SUPPLIER_CHANCE["big" if sum(parts.values()) >= AI_BIG_MODULE else "small"]
        for part, need in parts.items():
            short = need - stock.get(part, 0)
            stock[part] = max(0, stock.get(part, 0) - need)
            if short <= 0 or team.part_avail_year(part) > game.year:
                continue
            # an AI covering for a player always takes the standard supplier
            supplier = "standard" if team.roles["finance"] else game.rng.choices(*zip(*chances.items()))[0]
            if int((team.credits - reserve) / team.part_cost(part, supplier) + 1e-9) < short:
                supplier = "standard"
            qty = min(short, int((team.credits - reserve) / team.part_cost(part, supplier) + 1e-9))
            if qty < 1:
                return 0                # wait until this one is affordable
            _do(game, team, "finance", "choose_supplier", supplier=supplier)
            return AI_DELAY_SECONDS / 2 if _do(game, team, "finance", "buy", part=part, qty=qty) else 0
    return 0


_MOVES = {"ceo": _ceo, "factory": _factory, "engineer": _engineer, "finance": _finance}
