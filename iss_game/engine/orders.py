"""What the CEO has set in motion. Nothing a CEO decides touches the current year: it all takes effect at the start of the
next one, so the team never has to wait for the boardroom. Orders lapse if the station is finished or the game ends first.
"""
from __future__ import annotations

from ..data.rules import DEFECT_DECAY, EXPOSURE_DECAY


def add(team, kind, effects, land, **details):
    """land(game, team, order) carries the order out next year. The effects are only used for the forecast."""
    team.orders.append({"kind": kind, "effects": effects, "land": land, **details})


def carry_out(game, team):
    """Call once the team's new year has been set up."""
    orders, team.orders = team.orders, []
    for order in orders:
        order["land"](game, team, order)


def count(team, *kinds):
    return sum(order["kind"] in kinds for order in team.orders)


def dirty_money(effects):
    """What a scandal is fined on (see SCANDAL_FINE_MULTIPLIER)."""
    return max(0, effects.get("at_stake", effects.get("ceo", 0))) if effects.get("exposure", 0) > 0 else 0


def forecast(team):
    """Next year's exposure, dirty money and defect risk if no scandal breaks first, counting what is already ordered."""
    effects = [order["effects"] for order in team.orders]
    return {"exposure": max(0, team.exposure - EXPOSURE_DECAY) + sum(e.get("exposure", 0) for e in effects),
            "integrity": team.integrity + sum(e.get("integrity", 0) for e in effects),
            "ill_gotten": team.ill_gotten + sum(map(dirty_money, effects)),
            "defect": max(0, team.defect - DEFECT_DECAY) + sum(e.get("defect", 0) for e in effects)}
