"""Decisions a player still has to make this year. Nothing is chosen for them, so they can't finish the year until
this list is empty. team.choices records the year's choices and is cleared every year.
"""
from __future__ import annotations

from ..data.components import MODULES
from . import engineering, factory, finance


def todo(game, team, player):
    """What this player must still decide, as short sentences."""
    if game.phase != "playing" or team.finished:
        return []
    mine = [role for role, holder in team.roles.items() if holder == player]
    return [text for role in mine for text in _TODO[role](game, team)]


def _ceo(game, team):
    return ["make your boardroom decision"] if team.pending and "proposal" not in team.pending else []


def _finance(game, team):
    left = [] if "budget" in team.choices else ["choose next year's budget"]
    cost = finance.next_investment_cost(team)
    if cost is not None and cost <= team.credits and "invest" not in team.choices:
        left.append("invest or pass")
    return left


def _factory(game, team):
    if team.build:
        return ["ship the finished module or start over"] if factory.is_done(team.build) else []
    if "build" not in team.choices and factory.buildable(team):
        return ["choose a module to build, or build nothing"]
    return []


def _engineer(game, team):
    if team.pending and "proposal" in team.pending:
        return ["sign the CEO's deal or object"]
    if "launch" not in team.choices and engineering.can_launch(team):
        return ["launch or hold {}".format(MODULES[team.stage]["name"])]
    return []


_TODO = {"ceo": _ceo, "finance": _finance, "factory": _factory, "engineer": _engineer}
