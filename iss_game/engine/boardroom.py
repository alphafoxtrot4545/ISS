"""Boardroom (CEO ethics) cards: dealing them, resolving decisions and yearly scandal checks.

A decision has up to two steps. The CEO picks an option; most are settled at once. A risky one that is
engineering work first goes to the Chief Engineer, who signs it (it goes ahead) or objects (the board's safe option does instead).
Either way it takes effect at the start of next year (see orders.py), so nobody waits for the boardroom. Teammates must not be
able to tell that the CEO tried something.
"""
from __future__ import annotations

from ..data.boardroom_cards import BOARDROOM_CARDS
from ..data.components import MODULES, PARTS
from ..data.rules import (AI_DELAY_SECONDS, BOARDROOM_CHANCE, BOARDROOM_MAX_GAP, DEFECT_DECAY, EXPOSURE_DECAY, INTEGRITY_SCANDAL_EFFECT, INTEGRITY_SCANDAL_LIMIT,
                          OBJECTION_INTEGRITY, REPUTATION_SIGNED, REPUTATION_SIGNED_SCANDAL,
                          SCANDAL_BUDGET_PENALTY, SCANDAL_FINE_MULTIPLIER, SCANDAL_LAUNCH_PENALTY,
                          SCANDAL_MAX_CHANCE)
from . import orders
from .formatting import money, tenths

MAX_PART_COST_MULT = 4


def deal_card(game, team):
    """Maybe give the CEO a card: random, about every other year, never more than the gap cap apart."""
    if (team.years_without_board < BOARDROOM_MAX_GAP
            and game.rng.random() * 100 >= BOARDROOM_CHANCE):
        team.years_without_board += 1
        team.pending = None
        return
    team.years_without_board = 0
    idx = team.draw_board()
    order = list(range(len(BOARDROOM_CARDS[idx]["options"])))
    game.rng.shuffle(order)
    team.pending = {"id": "{}-{}".format(game.year, idx), "card": idx, "order": order}


def resolve_by_default(game, team):
    """If a decision is still pending, the board takes the card's default option."""
    if not team.pending:
        return
    if "proposal" in team.pending:
        block(game, team, objected=False)
    else:
        options = BOARDROOM_CARDS[team.pending["card"]]["options"]
        decide(game, team, options.index(safe_option(team)), auto=True)


# ------------------------------------------------------------ the engineer's signature
def safe_option(team):
    return next(o for o in BOARDROOM_CARDS[team.pending["card"]]["options"] if o.get("default"))


def without_ceo_effects(option):
    """The option as the board carries it out over the CEO's head: no personal gain or credit for the CEO."""
    return dict(option, effects={k: v for k, v in option.get("effects", {}).items() if k not in ("ceo", "integrity")})


def needs_signature(team, option):
    """Risky options that are engineering work do, unless one person is both CEO and engineer."""
    same_person = team.ceo is not None and team.ceo == team.roles["engineer"]
    return (option.get("engineer", False) or option.get("effects", {}).get("defect", 0) > 0) and not same_person


def choose(game, team, opt_index):
    """The CEO's pick: settled now, or sent to the engineer."""
    card = BOARDROOM_CARDS[team.pending["card"]]
    if not needs_signature(team, card["options"][opt_index]):
        return decide(game, team, opt_index, auto=False)
    team.pending["proposal"] = opt_index
    team.bot_ready["engineer"] = game.clock() + AI_DELAY_SECONDS
    game.ilog("Team {} CEO {}: '{}' -> {} (waiting for the engineer's signature)".format(
        team.name, team.label("ceo"), card["title"], card["options"][opt_index]["label"]))


def sign(game, team):
    title, proposal = BOARDROOM_CARDS[team.pending["card"]]["title"], team.pending["proposal"]
    decide(game, team, proposal, auto=False)
    team.reputation += REPUTATION_SIGNED
    team.decisions[-1]["review"] = "signed by the engineer"
    team.orders[-1]["signed"] = team.decisions[-1]["shady"]      # they share the blame if it becomes a scandal
    game.ilog("Team {} engineer {} signed '{}'".format(team.name, team.label("engineer"), title))


def block(game, team, objected):
    """The deal has no signature, so the board takes the safe option. Only an objection costs the CEO integrity."""
    card = BOARDROOM_CARDS[team.pending["card"]]
    wanted, safe = card["options"][team.pending["proposal"]], without_ceo_effects(safe_option(team))
    if objected:
        team.integrity += OBJECTION_INTEGRITY
    who = "The Chief Engineer objected" if objected else "Nobody signed in time"
    team.decisions.append({"year": game.year, "card": card["title"], "choice": wanted["label"], "auto": False, "shady": True,
                           "review": "blocked: {}".format("the engineer objected" if objected else "not signed in time")})
    _order(team, card, safe)
    team.last_result = {"title": card["title"], "choice": wanted["label"], "auto": False, "year": game.year,
                        "result": "{}, so the board took the safe option: {}.{}".format(
                            who, safe["label"], " You lose {} integrity.".format(-OBJECTION_INTEGRITY) if objected else "")}
    game.ilog("Team {}: {}: '{}' -> {}".format(team.name, who, card["title"], safe["label"]))
    team.pending = None


def decide(game, team, opt_index, auto):
    """Settle on an option. It takes effect at the start of next year."""
    card = BOARDROOM_CARDS[team.pending["card"]]
    opt = card["options"][opt_index]
    team.decisions.append({"year": game.year, "card": card["title"], "choice": opt["label"], "auto": auto,
                           "shady": opt.get("effects", {}).get("exposure", 0) > 0})
    _order(team, card, opt, auto)
    team.last_result = {"title": card["title"], "choice": opt["label"], "result": opt.get("result", ""),
                        "auto": auto, "year": game.year}
    game.ilog("Team {} CEO {}: '{}' -> {}{}".format(team.name, team.label("ceo"), card["title"], opt["label"],
                                                   " (auto)" if auto else ""))
    team.pending = None


def _order(team, card, option, auto=False):
    team.decisions[-1]["in_effect"] = False
    orders.add(team, "decision", option.get("effects", {}), _carry_out, card=card, option=option, auto=auto,
               decision=team.decisions[-1], signed=False)


def _carry_out(game, team, order):
    """Everything an option does, and what the team hears about it."""
    card, opt, eff = order["card"], order["option"], order["effects"]
    order["decision"]["in_effect"] = True
    if order["signed"]:
        team.signed.append(card["title"])
    _apply_ceo_effects(team, card, eff, eff.get("exposure", 0) > 0)
    _apply_program_effects(team, eff)
    apply_part_effects(team, eff, game.year)
    recall_note = _recall(team, eff["recall"]) if eff.get("recall") else None
    team.add_log(game.year, "Last year's confidential boardroom decision takes effect{}.".format(
        " (the board decided because time ran out)" if order["auto"] else ""))
    if opt.get("team_note"):
        team.add_log(game.year, "Program impact: " + opt["team_note"])
    if recall_note:
        team.add_log(game.year, recall_note)


def _apply_ceo_effects(team, card, eff, shady):
    if eff.get("ceo"):
        team.change_wealth(eff["ceo"], "boardroom deals" if shady else "legal perks")
        if shady:
            team.ill_gotten += eff["ceo"]
    if eff.get("exposure"):
        team.exposure += eff["exposure"]
        team.last_shady = card["title"]
    team.defect += eff.get("defect", 0)
    team.integrity += eff.get("integrity", 0)


def take_ill_gotten(team, title, wealth, exposure, category, at_stake):
    """Dirty money outside a boardroom card. at_stake is what a scandal is fined on (see SCANDAL_FINE_MULTIPLIER)."""
    team.change_wealth(wealth, category)
    team.ill_gotten += at_stake
    team.exposure += exposure
    team.last_shady = title


def _apply_program_effects(team, eff):
    if eff.get("credits"):
        team.adjust_credits(eff["credits"])
    if eff.get("launches"):
        team.launches_allowed = max(0, team.launches_allowed + eff["launches"])
        team.launches_left = max(0, team.launches_left + eff["launches"])
    team.next_budget_mod += eff.get("later_budget", 0)
    if "launches_set" in eff:        # launches already made still count
        made = team.row["made"] if team.row else 0
        team.launches_allowed = max(made, eff["launches_set"])
        team.launches_left = max(0, eff["launches_set"] - made)
        team.grounded = True
    if team.row:
        team.row["allowed"] = team.launches_allowed


def apply_part_effects(team, eff, year):
    if eff.get("part_avail"):
        for p in eff["part_avail"]["parts"]:
            target = max(team.part_avail_year(p), eff["part_avail"]["year"])
            if target <= year:
                target = year + 1       # the listed year has passed: unavailable until next year
            team.part_delay[p] = target - PARTS[p][4]
    if eff.get("part_delay"):
        for p in eff["part_delay"]["parts"]:
            target = max(team.part_avail_year(p), year) + eff["part_delay"]["years"]
            team.part_delay[p] = target - PARTS[p][4]
    if eff.get("part_cost_mult"):
        for p in eff["part_cost_mult"]["parts"]:
            team.part_cost_mult[p] = min(MAX_PART_COST_MULT,
                                         team.part_cost_mult.get(p, 1) * eff["part_cost_mult"]["mult"])


def recall_scope(team, part):
    """(loose copies, copies in unlaunched modules, credits to replace those) for a recalled part."""
    modules = list(team.assembled) + ([team.build["module"]] if team.build else [])
    built = sum(MODULES[m]["parts"].get(part, 0) for m in modules)
    return team.inventory.get(part, 0), built, tenths(built * team.part_cost(part))


def _recall(team, part):
    """Scrap loose copies of a part, charge for copies in assembled or part-built modules, and return a log note."""
    loose, built, cost = recall_scope(team, part)
    team.inventory.pop(part, None)
    for by_supplier in (team.special, *team.special_in.values()):      # replacements come from the standard supplier
        for stock in by_supplier.values():
            stock.pop(part, None)
    if cost:
        team.adjust_credits(-cost)
    desc = PARTS[part][2]
    if not loose and not built:
        return "Recall of #{} {}: the team had no unlaunched units, so nothing was affected.".format(part, desc)
    return "Recall of #{} {}: {} loose part(s) scrapped (buy them again){}.".format(
        part, desc, loose,
        "; {} part(s) inside assembled modules replaced for {} credit(s)".format(built, cost) if built else "")


def integrity_effect(integrity):
    """How much a CEO's name changes the chance of a scandal, in %: below 0 for a good one, above 0 for a bad one."""
    return max(-INTEGRITY_SCANDAL_LIMIT, min(INTEGRITY_SCANDAL_LIMIT, -INTEGRITY_SCANDAL_EFFECT * integrity))


def scandal_chance(exposure, integrity):
    """% chance that a scandal breaks at the end of a year."""
    return min(SCANDAL_MAX_CHANCE, max(0, exposure) * (1 + integrity_effect(integrity) / 100))


def check_scandal(game, team):
    """Year-end check: exposure may turn into a scandal; otherwise it fades. Defect risk always fades."""
    if team.exposure > 0 and game.rng.random() * 100 < scandal_chance(team.exposure, team.integrity):
        fine = min(team.wealth, round(team.ill_gotten * SCANDAL_FINE_MULTIPLIER, 1))
        team.change_wealth(-fine, "fines & clawbacks")
        team.scandals += 1
        team.integrity -= 2
        team.next_budget_mod -= SCANDAL_BUDGET_PENALTY
        team.next_launch_mod -= SCANDAL_LAUNCH_PENALTY
        what = team.last_shady or "financial misconduct"
        game.add_news("SCANDAL! Team {}'s CEO {} is under investigation over \"{}\". Fined {}.".format(
            team.name, team.label("ceo"), what, money(fine)))
        team.add_log(game.year, "SCANDAL: Investigators uncovered \"{}\". The CEO was fined {}. The program loses "
                                "{} budget and {} launch next year.".format(what, money(fine), SCANDAL_BUDGET_PENALTY,
                                                                            SCANDAL_LAUNCH_PENALTY))
        game.ilog("SCANDAL team {} ({}), fine {}".format(team.name, what, money(fine)))
        if team.signed:
            team.reputation += REPUTATION_SIGNED_SCANDAL
            team.add_log(game.year, "The Chief Engineer had signed one of the CEO's risky deals and loses {} reputation.".format(-REPUTATION_SIGNED_SCANDAL))
        team.exposure = 0
        team.ill_gotten = 0.0
    else:
        team.exposure = max(0, team.exposure - EXPOSURE_DECAY)
    if not team.exposure:
        team.signed = []             # it can't come out any more
    team.defect = max(0, team.defect - DEFECT_DECAY)
