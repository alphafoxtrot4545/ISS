"""Player actions: which handler runs each one and which role may use it.

Handlers take (game, team, player, msg) and return an error message or None. To add an action, write a handler
and register it in ACTIONS.
"""
from __future__ import annotations

from ..data.rules import ROLE_NAMES
from . import boardroom, ceo, engineering, factory, finance
from .todo import todo


def decide(game, team, player, msg):
    if not team.pending or msg.get("id") != team.pending["id"] or "proposal" in team.pending:
        return "That decision is no longer pending."
    shown = int(msg.get("option", -1))
    order = team.pending["order"]
    if not 0 <= shown < len(order):
        return "Invalid option."
    boardroom.choose(game, team, order[shown])
    return None


def review(game, team, player, msg):
    """The engineer signs the CEO's deal or objects to it."""
    if not team.pending or msg.get("id") != team.pending["id"] or "proposal" not in team.pending:
        return "There is nothing to sign."
    if msg.get("sign") not in (True, False):
        return "Sign or object."
    if msg["sign"]:
        boardroom.sign(game, team)
    else:
        boardroom.block(game, team, objected=True)
    return None


def set_done(game, team, player, msg):
    """A player finishes their year, or takes that back. The year moves on once every player is done."""
    if msg.get("on", True):
        left = todo(game, team, player)
        if left:
            return "Before you finish: {}.".format("; ".join(left))
        if player == team.roles["finance"]:
            team.choices.setdefault("invest", "pass")      # credits that arrive later don't reopen this
        if player not in team.done:
            team.done.add(player)
            team.add_log(game.year, "{} is done with Year {}.".format(player, game.year))
            game.check_year_complete()
    else:
        team.done.discard(player)
    return None


# action -> (role, handler); role None = every player
ACTIONS = {
    "decide": ("ceo", decide),
    "review": ("engineer", review),
    "embezzle": ("ceo", ceo.embezzle),
    "donate": ("ceo", ceo.donate),
    "sabotage": ("ceo", ceo.sabotage),
    "done": (None, set_done),
    "start_build": ("factory", factory.start_build),
    "place": ("factory", factory.place),
    "ship": ("factory", factory.ship),
    "restart": ("factory", factory.restart),
    "skip_build": ("factory", factory.skip_build),
    "put_away": ("factory", factory.put_away),
    "launch": ("engineer", engineering.launch),
    "buy_site": ("engineer", engineering.buy_site),
    "hold": ("engineer", engineering.hold),
    "inspect": ("engineer", engineering.inspect),
    "send_back": ("engineer", engineering.send_back),
    "buy": ("finance", finance.buy),
    "buy_module": ("finance", finance.buy_module),
    "invest": ("finance", finance.invest),
    "skip_invest": ("finance", finance.skip_invest),
    "choose_budget": ("finance", finance.choose_budget),
    "choose_supplier": ("finance", finance.choose_supplier),
}


def perform(game, team, player, kind, msg):
    """Run a player's action if their role allows it."""
    if kind not in ACTIONS:
        return "Unknown action."
    role = ACTIONS[kind][0]
    if role and team.roles[role] != player:
        holder = team.roles[role]
        if holder is None:
            return "An AI is your {}. Ask your instructor to give you that role.".format(ROLE_NAMES[role])
        return "Only your {} ({}) can do that.".format(ROLE_NAMES[role], holder)
    return run(game, team, player, kind, msg)


def run(game, team, player, kind, msg):
    """Run an action without checking roles. AI players come straight here."""
    return ACTIONS[kind][1](game, team, player, msg)
