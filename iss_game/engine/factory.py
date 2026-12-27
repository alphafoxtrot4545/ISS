"""The factory floor: building one module at a time from a bin of parts.

team.build is the module on the floor; its "filled" maps each filled slot to the part's (dx, dy) offset from a
perfect fit. Mistakes and loose fits stay hidden: only the Factory Lead's own view (and the
instructor's) may include them. The build clock lives in team.build_seconds and survives restarts and rework.
"""
from __future__ import annotations

import math

from ..data.blueprints import BLUEPRINTS
from ..data.components import MODULES, NUM_STAGES
from ..data.rules import (FAST_BUILD_REBATE, FIT_MAX_RISK, FIT_REACH, FIT_RISK_PER_UNIT, MAX_FAIL_CHANCE, MISTAKE_RISK, MODULES_PER_YEAR, PAR_BASE_SECONDS, PAR_SECONDS_PER_PART)


def par_seconds(idx):
    return PAR_BASE_SECONDS + PAR_SECONDS_PER_PART * len(BLUEPRINTS[idx])


def is_done(build):
    return len(build["filled"]) == len(BLUEPRINTS[build["module"]])


def built_this_year(team):
    return team.row is not None and len(team.row["assembled"]) >= MODULES_PER_YEAR


def buildable(team):
    """Modules the factory could start now."""
    if team.build or built_this_year(team):
        return []
    return [i for i in range(team.stage, NUM_STAGES) if i not in team.assembled and not team.missing_parts(i)]


def fit_risk(offset):
    """Launch risk (%) from one part sitting this far from its outline."""
    return min(FIT_MAX_RISK, math.ceil(FIT_RISK_PER_UNIT * math.hypot(*offset)))


def build_risk(build):
    total = build["mistakes"] * MISTAKE_RISK + sum(fit_risk(o) for o in build["filled"].values())
    return min(MAX_FAIL_CHANCE, total)


def clock_running(game, team):
    """The clock runs until the module ships, except when nobody is online."""
    return game.phase == "playing" and bool(game.online_members(team))


def sync_clock(game, team):
    """Add the time since the last call. Call before and after anything that may start or stop the clock."""
    if not team.build:
        return
    now = game.clock()
    if clock_running(game, team):
        idx = team.build["module"]
        team.build_seconds[idx] = team.build_seconds.get(idx, 0.0) + max(0.0, now - team.build["mark"])
    team.build["mark"] = now


# ----------------------------------------------------------------- actions
def start_build(game, team, player, msg):
    idx = int(msg.get("module", -1))
    if not 0 <= idx < NUM_STAGES:
        return "Invalid module."
    name = MODULES[idx]["name"]
    if not team.build and built_this_year(team):
        return "The factory can only build {} module a year.".format(MODULES_PER_YEAR)
    if team.build:
        return "Finish or put away {} first.".format(MODULES[team.build["module"]]["name"])
    if idx < team.stage or idx in team.assembled:
        return "{} is already assembled.".format(name)
    missing = team.missing_parts(idx)
    if missing:
        return "Missing parts for {}: {}".format(name, ", ".join("#{} x{}".format(p, n) for p, n in missing.items()))
    team.take_parts(idx)
    # the team's spare parts lie in the bin too, one of each kind, so overstocking makes mistakes easier
    parts_bin = [s["part"] for s in BLUEPRINTS[idx]] + [p for p in team.inventory if p not in MODULES[idx]["parts"]]
    game.rng.shuffle(parts_bin)
    team.build = {"module": idx, "filled": {}, "mistakes": 0, "restarts": 0, "bin": parts_bin,
                  "mark": game.clock()}
    team.build_seconds.setdefault(idx, 0.0)
    team.add_log(game.year, "{} started assembling {}.".format(player, name))
    return None


def skip_build(game, team, player, msg):
    team.choices["build"] = "skip"
    return None


def place(game, team, player, msg):
    if not team.build:
        return "There is nothing on the factory floor."
    slots = BLUEPRINTS[team.build["module"]]
    slot, part = int(msg.get("slot", -1)), str(msg.get("part"))
    if not 0 <= slot < len(slots) or part not in team.build["bin"]:
        return "Invalid part or slot."
    if slot in team.build["filled"]:
        return "That slot is already filled."
    offset = _offset(msg)
    if offset is None:
        return "That missed the slot."
    if slots[slot]["part"] != part:
        team.build["mistakes"] += 1
        return "Part #{} doesn't fit there. Forcing it strained the frame: hidden launch risk is now {}%.".format(
            part, build_risk(team.build))
    team.build["filled"][slot] = offset      # it stays there: the only fix is to start over
    return None


def _offset(msg):
    """The part's (dx, dy) from a perfect fit, or None if it is out of reach."""
    offset = (round(float(msg.get("dx")), 1), round(float(msg.get("dy")), 1))
    return offset if math.hypot(*offset) <= FIT_REACH else None      # also rejects NaN


def ship(game, team, player, msg):
    """The Factory Lead accepts the hidden risk. A build never ships by itself, however good it is."""
    if not team.build or not is_done(team.build):
        return "The module isn't finished yet."
    _finish(game, team, player)
    return None


def restart(game, team, player, msg):
    """Start over: clears all risk, but the clock keeps its time. Not announced to the team."""
    if not team.build:
        return "There is nothing on the factory floor."
    team.build["filled"].clear()
    team.build["mistakes"] = 0
    team.build["restarts"] += 1
    return None


def put_away(game, team, player, msg):
    if not team.build:
        return "There is nothing on the factory floor."
    idx = team.build["module"]
    team.return_parts(idx)
    team.build = None
    team.add_log(game.year, "{} put {} away unfinished.".format(player, MODULES[idx]["name"]))
    return None


def _finish(game, team, player):
    build, idx = team.build, team.build["module"]
    module, par = MODULES[idx], par_seconds(idx)
    sync_clock(game, team)
    seconds = team.build_seconds[idx]
    risk = build_risk(build)
    team.assembled.add(idx)
    team.module_risk[idx] = risk
    team.build = None
    team.row["assembled"].append(module["short"])
    team.builds.append({"year": game.year, "module": idx, "by": player, "seconds": seconds, "par": par,
                        "risk": risk, "parts_risk": team.parts_risk(idx), "restarts": build["restarts"], "outcome": "not launched"})
    team.add_log(game.year, "{} finished assembling {} in {} seconds (par {}).".format(
        player, module["name"], round(seconds), par))
    if len(BLUEPRINTS[idx]) > 1 and seconds <= par and idx not in team.rebated:
        team.rebated.add(idx)
        team.adjust_credits(FAST_BUILD_REBATE)
        team.add_log(game.year, "Fast assembly returned {} credit.".format(FAST_BUILD_REBATE))


def record_outcome(team, idx, outcome):
    """Note what became of the latest build of a module, for the final report."""
    for b in reversed(team.builds):
        if b["module"] == idx:
            b["outcome"] = outcome
            return
