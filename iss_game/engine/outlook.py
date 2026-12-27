"""Spells out what each boardroom option would do, with exact odds, for the CEO to read before deciding.

Everything is worked out from the card's effects, the team's current state and the rules, so it can't disagree with them.
"""
from __future__ import annotations

import copy

from ..data.boardroom_cards import BOARDROOM_CARDS
from ..data.components import PARTS
from ..data.rules import (CEO_REPUTATION_PER_INTEGRITY, DEFECT_DECAY, EXPOSURE_DECAY, SCANDAL_BUDGET_PENALTY,
                          SCANDAL_FINE_MULTIPLIER, SCANDAL_LAUNCH_PENALTY, OBJECTION_INTEGRITY,
                          REPUTATION_FAILED_LAUNCH, REPUTATION_SIGNED, REPUTATION_SIGNED_SCANDAL)
from . import boardroom, orders
from .formatting import money


def scandal_odds(exposure, integrity=0):
    """(% chance at the end of the year, % chance of ever being caught as the exposure fades)."""
    now, clean = boardroom.scandal_chance(exposure, integrity), 1.0
    while exposure > 0:
        clean *= 1 - boardroom.scandal_chance(exposure, integrity) / 100
        exposure -= EXPOSURE_DECAY
    return round(now), round(100 * (1 - clean))


def review(team, year):
    """What the engineer reads before signing or objecting: (if signed, if blocked)."""
    signed = consequences(team, BOARDROOM_CARDS[team.pending["card"]]["options"][team.pending["proposal"]], year, "engineer")
    blocked = consequences(team, boardroom.without_ceo_effects(boardroom.safe_option(team)), year, "engineer")
    return signed, blocked + [{"tone": "info", "text": "The CEO gets nothing and loses {} integrity".format(-OBJECTION_INTEGRITY)},
                              {"tone": "info", "text": "Your reputation doesn't change"}]


def consequences(team, option, year, reader="ceo"):
    """A list of {"tone": "good" | "bad" | "info", "text": ...} for one option, worded for the CEO or the engineer.

    The option would take effect next year, so the odds are worked out from the forecast for that year."""
    eff, lines, ahead = option.get("effects", {}), [], orders.forecast(team)

    def add(good, text):
        lines.append({"tone": "info" if good is None else "good" if good else "bad", "text": text})

    def amount(key, text):
        if eff.get(key):
            add(eff[key] > 0, text.format("{:+d}".format(eff[key])))

    if eff.get("ceo"):
        verb = ("gain" if eff["ceo"] > 0 else "lose") + ("" if reader == "ceo" else "s")
        add(eff["ceo"] > 0 if reader == "ceo" else None, "{} {} {} personally".format("You" if reader == "ceo" else "The CEO", verb, money(abs(eff["ceo"]))))
    if reader == "engineer" and boardroom.needs_signature(team, option):
        add(True, "You gain {} reputation now, for being a team player".format(REPUTATION_SIGNED))
    if eff.get("integrity") and reader == "ceo":
        n = eff["integrity"]
        change = boardroom.integrity_effect(ahead["integrity"] + n) - boardroom.integrity_effect(ahead["integrity"])
        add(n > 0, "{:+d} integrity: you {} {} at the end of the game{}".format(
            n, "gain" if n > 0 else "lose", money(abs(n) * CEO_REPUTATION_PER_INTEGRITY),
            ", and scandals become {}% {} likely".format(abs(change), "less" if change < 0 else "more") if change else ""))
    amount("credits", "{} credits for the team next year")
    amount("later_budget", "{} credits in the budget of year " + str(year + 2))
    amount("launches", "{} launches next year")
    if "launches_set" in eff:
        add(eff["launches_set"] > 0, "Launches next year become {}".format(eff["launches_set"]))
    if eff.get("defect"):
        add(False, "+{}% risk of losing the rocket on every launch ({}% in all next year), fading {} points a year".format(
            eff["defect"], ahead["defect"] + eff["defect"], DEFECT_DECAY))
        if reader == "engineer":
            add(False, "Every rocket you lose costs you {} reputation".format(-REPUTATION_FAILED_LAUNCH))
    _parts(team, eff, year + 1, add)
    if reader == "ceo" or eff.get("exposure"):
        _scandal(ahead, eff, add, reader)
    if reader == "ceo" and team.pending and boardroom.needs_signature(team, option):
        add(None, "Needs your Chief Engineer's signature. If they object, you get nothing and lose {} integrity, and the board "
                  "takes the safe option: {}".format(-OBJECTION_INTEGRITY, boardroom.safe_option(team)["label"]))
    return lines or [{"tone": "info", "text": "No effect on you or the team"}]


def _parts(team, eff, year, add):
    after = copy.copy(team)          # try the effects out on a copy
    after.part_delay, after.part_cost_mult = dict(team.part_delay), dict(team.part_cost_mult)
    boardroom.apply_part_effects(after, eff, year)
    for p in PARTS:
        name = "#{} {}".format(p, PARTS[p][2])
        if after.part_avail_year(p) != team.part_avail_year(p):
            add(False, "From next year, {} can't be bought until year {}".format(name, after.part_avail_year(p)))
        if after.part_cost(p) != team.part_cost(p):
            add(after.part_cost(p) < team.part_cost(p), "{} costs {} credits instead of {} from next year on".format(
                name, after.part_cost(p), team.part_cost(p)))
    if eff.get("recall"):
        part = eff["recall"]
        loose, built, cost = boardroom.recall_scope(team, part)
        add(False if loose or built else None, "Recall of #{} {} next year. As things stand: {} in stock scrapped, {} in unlaunched modules replaced "
                                               "for {} credits".format(part, PARTS[part][2], loose, built, cost))


def _scandal(ahead, eff, add, reader):
    gained = eff.get("exposure", 0)
    exposure = ahead["exposure"] + gained
    if exposure <= 0:
        add(True if gained < 0 else None, "No risk of a scandal")
        return
    integrity = ahead["integrity"] + eff.get("integrity", 0)
    now, ever = scandal_odds(exposure, integrity)
    before = "" if not gained or ahead["exposure"] <= 0 else " (up from {}%)".format(scandal_odds(ahead["exposure"], ahead["integrity"])[0])
    add(None if gained <= 0 else False, "{}: {}% chance at the end of next year{}, {}% chance of being caught before it "
        "blows over".format("Scandal" if gained > 0 else "Scandal risk from earlier choices", now, before, ever))
    dirty = ahead["ill_gotten"] + orders.dirty_money(eff)
    add(None if gained <= 0 else False, "If caught: {} fined {}, and the team loses {} credits and {} launch the year after".format(
        "you're" if reader == "ceo" else "you lose {} reputation, the CEO is".format(-REPUTATION_SIGNED_SCANDAL), money(dirty * SCANDAL_FINE_MULTIPLIER), SCANDAL_BUDGET_PENALTY, SCANDAL_LAUNCH_PENALTY))
