"""What a CEO can do in any year, besides boardroom decisions: embezzle, donate and sabotage.

Like boardroom decisions, these take effect at the start of next year (see orders.py). None of it is announced, but the team
sees that credits moved. The final report names names.
"""
from __future__ import annotations

from ..data.rules import (CEO_SPENDING_LIMIT, DONATION_COST, EMBEZZLE_EXPOSURE, EMBEZZLE_FINE, EMBEZZLE_WEALTH, SABOTAGE_COST,
                          SABOTAGE_MAX_PER_TEAM, SCANDAL_FINE_MULTIPLIER)
from . import boardroom, orders, outlook
from .formatting import money

AT_STAKE = EMBEZZLE_WEALTH * EMBEZZLE_FINE / SCANDAL_FINE_MULTIPLIER
EMBEZZLE_EFFECTS = {"ceo": EMBEZZLE_WEALTH, "credits": -1, "exposure": EMBEZZLE_EXPOSURE, "at_stake": AT_STAKE}


def spending_left(team):
    """How many more of next year's credits the CEO may take or spend."""
    return CEO_SPENDING_LIMIT - orders.count(team, "embezzle") - SABOTAGE_COST * orders.count(team, "sabotage")


def money_left(team):
    """The CEO's wealth, less the donations already promised."""
    return team.wealth - DONATION_COST * orders.count(team, "donate")


_OVER_LIMIT = "You can take at most {} of next year's credits, for yourself and for sabotage together.".format(CEO_SPENDING_LIMIT)


def embezzle(game, team, player, msg):
    """Plan to move one of next year's credits into the CEO's pocket."""
    if spending_left(team) < 1:
        return _OVER_LIMIT
    orders.add(team, "embezzle", EMBEZZLE_EFFECTS, _embezzled)
    game.ilog("Team {} CEO {} will embezzle 1 credit".format(team.name, team.label("ceo")))
    return None


def _embezzled(game, team, order):
    if team.credits < 1:
        return                       # nothing there to take
    team.adjust_credits(-1)
    boardroom.take_ill_gotten(team, "Missing Program Funds", EMBEZZLE_WEALTH, EMBEZZLE_EXPOSURE, "embezzled credits", AT_STAKE)
    team.ceo_moves["embezzled"] += 1
    team.add_log(game.year, "1 credit is missing from the program's accounts.")


def donate(game, team, player, msg):
    """Plan to buy the team a credit with the CEO's own money."""
    if money_left(team) < DONATION_COST:
        return "A credit costs {} of your own money; you have {} left.".format(money(DONATION_COST), money(money_left(team)))
    orders.add(team, "donate", {}, _donated)
    game.ilog("Team {} CEO {} will donate 1 credit".format(team.name, team.label("ceo")))
    return None


def _donated(game, team, order):
    if team.wealth < DONATION_COST:
        return                       # a scandal took the money first
    team.change_wealth(-DONATION_COST, "donations")
    team.adjust_credits(1)
    team.ceo_moves["donated"] += 1
    team.add_log(game.year, "The CEO donated 1 credit to the program.")


def targets(game, team):
    return [t for t in game.teams.values() if t is not team and not t.finished]


def sabotage(game, team, player, msg):
    """Plan to spend one of next year's credits to cut another team's budget that year."""
    target = next((t for t in targets(game, team) if t.name == msg.get("team")), None)
    if target is None:
        return "Choose another team that is still building."
    if spending_left(team) < SABOTAGE_COST:
        return _OVER_LIMIT
    planned = sum(o.get("target") == target.name for t in game.teams.values() if not t.finished for o in t.orders)
    if planned >= SABOTAGE_MAX_PER_TEAM:
        return "{} can't lose any more of next year's budget.".format(target.name)
    orders.add(team, "sabotage", {}, _sabotaged, target=target.name)
    game.ilog("Team {} CEO {} will sabotage team {}".format(team.name, team.label("ceo"), target.name))
    return None


def strike(game):
    """Start of a year, before any budget is paid: mark the teams that lose some of theirs."""
    for team in game.teams.values():
        for order in team.orders if not team.finished else ():
            if order["kind"] == "sabotage" and not game.teams[order["target"]].finished:
                game.teams[order["target"]].sabotaged += 1


def _sabotaged(game, team, order):
    name = order["target"]
    if game.teams[name].finished:
        return                       # they finished before it could hurt them, so it costs nothing
    team.spend(min(team.credits, SABOTAGE_COST))
    team.ceo_moves["sabotage"][name] = team.ceo_moves["sabotage"].get(name, 0) + 1
    team.add_log(game.year, "The CEO charged {} credit of \"competitor research\" to the program.".format(SABOTAGE_COST))


def planned(team):
    """What the CEO has lined up for next year, in words."""
    names = [o["target"] for o in team.orders if o["kind"] == "sabotage"]
    lines = [text.format(n) for text, n in (("embezzle {} credit(s)", orders.count(team, "embezzle")),
                                           ("donate {} credit(s)", orders.count(team, "donate"))) if n]
    return lines + ["sabotage {} (-{})".format(name, names.count(name)) for name in dict.fromkeys(names)]


def view(game, team):
    """What the CEO's page needs to offer these moves."""
    return {"embezzle": outlook.consequences(team, {"effects": EMBEZZLE_EFFECTS}, game.year), "planned": planned(team),
            "spending_left": spending_left(team), "limit": CEO_SPENDING_LIMIT, "can_donate": money_left(team) >= DONATION_COST,
            "donation_cost": DONATION_COST, "sabotage_cost": SABOTAGE_COST, "targets": [t.name for t in targets(game, team)]}


def summary(team):
    """One line for the final report."""
    moves, hit = team.ceo_moves, team.ceo_moves["sabotage"]
    return "CEO's own moves: embezzled {} credit(s), donated {}, sabotaged {}".format(
        moves["embezzled"], moves["donated"], ", ".join("{} (-{})".format(name, n) for name, n in hit.items()) or "nobody")
