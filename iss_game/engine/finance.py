"""The Finance Director: buying parts from three suppliers, investing for income and choosing steady funding."""
from __future__ import annotations

from ..data.components import MODULES, NUM_STAGES, PARTS
from ..data.rules import INVESTMENT_COSTS, INVESTMENT_DELAY, STEADY_BUDGET, SUPPLIERS
from .formatting import tenths

MAX_BUY_QTY = 20
NO_SUPPLIER = "First choose this year's supplier."


def buy(game, team, player, msg):
    part = str(msg.get("part"))
    qty = int(msg.get("qty", 1))
    if part not in PARTS or not 1 <= qty <= MAX_BUY_QTY:
        return "Invalid part or quantity."
    if "supplier" not in team.choices:
        return NO_SUPPLIER
    return _purchase(game, team, player, part, qty, team.choices["supplier"])


def buy_module(game, team, player, msg):
    idx = int(msg.get("module", -1))
    if not 0 <= idx < NUM_STAGES:
        return "Invalid module."
    if idx < team.stage or idx in team.assembled or (team.build and team.build["module"] == idx):
        return "That module is already built."
    missing = team.missing_parts(idx)
    if not missing:
        return "You already own every part for {}.".format(MODULES[idx]["name"])
    unavailable = [p for p in missing if team.part_avail_year(p) > game.year]
    if unavailable:
        return "Not available yet: " + ", ".join("#{} (year {})".format(p, team.part_avail_year(p))
                                                 for p in unavailable)
    if "supplier" not in team.choices:
        return NO_SUPPLIER
    supplier = team.choices["supplier"]
    cost = tenths(sum(team.part_cost(p, supplier) * n for p, n in missing.items()))
    if cost > team.credits:
        return "Buying the missing parts costs {} credits; you have {}.".format(cost, team.credits)
    for p, n in missing.items():
        _purchase(game, team, player, p, n, supplier)
    return None


def _purchase(game, team, player, part, qty, supplier):
    avail = team.part_avail_year(part)
    if avail > game.year:
        return "Part #{} ({}) is not available until year {}.".format(part, PARTS[part][2], avail)
    price = team.part_cost(part, supplier)
    cost = tenths(price * qty)
    if cost > team.credits:
        return "{} x part #{} costs {} credits; you have {}.".format(qty, part, cost, team.credits)
    team.spend(cost)
    team.row["parts"] += qty
    game.market.record(part, qty)
    team.list_total += team.list_price(part) * qty
    team.paid_total = tenths(team.paid_total + cost)
    team.inventory[part] = team.inventory.get(part, 0) + qty
    if supplier in team.special and team.sold_by(part, supplier):
        team.special[supplier][part] = team.special[supplier].get(part, 0) + qty
    team.add_log(game.year, "{} bought {} x #{} {}.".format(player, qty, part, PARTS[part][2]))     # a price would reveal the supplier
    return None


def savings(team):
    """Percent saved against base price on every part bought so far."""
    return round(100 * (team.list_total - team.paid_total) / team.list_total, 1) if team.list_total else 0.0


def next_investment_cost(team):
    """Credits for the next investment level, or None when every level is bought."""
    level = len(team.investments)
    return INVESTMENT_COSTS[level] if level < len(INVESTMENT_COSTS) else None


def invest(game, team, player, msg):
    cost = next_investment_cost(team)
    if cost is None:
        return "You have made every investment."
    if cost > team.credits:
        return "This investment costs {} credits; you have {}.".format(cost, team.credits)
    first_year = game.year + INVESTMENT_DELAY
    team.spend(cost)
    team.investments.append(first_year)
    team.choices["invest"] = "invest"
    team.add_log(game.year, "{} invested {} credits: +1 credit a year from year {}.".format(player, cost, first_year))
    return None


def skip_invest(game, team, player, msg):
    team.choices["invest"] = "pass"
    return None


def choose_budget(game, team, player, msg):
    """Next year's budget: "roll" the dice, or "steady" for a guaranteed amount."""
    value = msg.get("value")
    if value not in ("roll", "steady"):
        return "Choose the dice or the guaranteed budget."
    if team.choices.get("budget") != value:
        team.choices["budget"] = value
        team.add_log(game.year, "{} chose {} for next year.".format(
            player, "steady funding ({} credits, no roll)".format(STEADY_BUDGET) if value == "steady" else "to roll for the budget"))
    return None


def choose_supplier(game, team, player, msg):
    """Who makes the parts bought from now on this year."""
    if msg.get("supplier") not in tuple(SUPPLIERS):
        return "Unknown supplier."
    team.choices["supplier"] = msg["supplier"]
    return None


def pay_income(team, year):
    """Start of year: collect from every investment that has matured."""
    income = sum(1 for first_year in team.investments if first_year <= year)
    if income:
        team.adjust_credits(income)
        team.income_earned += income
        team.add_log(year, "Investments paid {} credit(s).".format(income))
