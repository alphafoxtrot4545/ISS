"""The Chief Engineer: launch go/no-go and inspections."""
from __future__ import annotations

from ..data.components import MODULES, NUM_STAGES
from ..data.launch_sites import LAUNCH_SITES
from ..data.rules import (CEO_FAILURE_CLAWBACK, CEO_LAUNCH_BONUS, INSPECTION_COST, LAUNCH_REWARD, LAUNCH_SITE_COST, MAX_FAIL_CHANCE,
                          REPUTATION_CLEAN_INSPECTION, REPUTATION_FAILED_LAUNCH, REPUTATION_FOUND_FAULT, REPUTATION_SAFE_LAUNCH, SUPPLIERS)
from . import factory


def known_risk(team):
    """Launch risk the engineer can see without an inspection, before the weather: past shortcuts and event cards."""
    return min(MAX_FAIL_CHANCE, team.defect + team.year_fail)


def open_sites(game, team):
    """Sites the team can launch from now, best weather first. Each launches once a year, but once all of them have, any one
    can take an extra launch from an event."""
    free = [s for s in team.sites if s not in team.used_sites] or team.sites
    return sorted(free, key=lambda s: game.weather[s]["risk"])


def can_launch(team):
    return team.stage in team.assembled and team.launches_left > 0 and team.credits >= team.launch_cost(team.stage)


def buy_site(game, team, player, msg):
    """Open another launch site. It adds a launch this year too, unless flights are grounded."""
    site = msg.get("site")
    if not isinstance(site, str) or site not in LAUNCH_SITES:
        return "Unknown launch site."
    if site in team.sites:
        return "Your team already has that launch site."
    if team.credits < LAUNCH_SITE_COST:
        return "A launch site costs {} credits; you have {}.".format(LAUNCH_SITE_COST, team.credits)
    team.spend(LAUNCH_SITE_COST)
    team.sites.append(site)
    if not team.grounded:
        team.launches_allowed += 1
        team.launches_left += 1
        team.row["allowed"] = team.launches_allowed
    team.add_log(game.year, "{} opened a launch site in {} for {} credits: 1 more launch every year{}.".format(
        player, LAUNCH_SITES[site]["name"], LAUNCH_SITE_COST, ", once flights resume" if team.grounded else ""))
    return None


def hold(game, team, player, msg):
    """Decide not to launch the next module this year."""
    if not can_launch(team):
        return "There is nothing to launch."
    team.choices["launch"] = "hold"
    team.add_log(game.year, "{} is holding {} on the ground this year.".format(player, MODULES[team.stage]["name"]))
    return None


def launch(game, team, player, msg):
    idx = int(msg.get("module", -1))
    if idx != team.stage:
        return "Modules must launch in order. Next up: {}.".format(MODULES[team.stage]["name"])
    module = MODULES[idx]
    if idx not in team.assembled:
        return "{} has not been assembled yet.".format(module["name"])
    if team.launches_left <= 0:
        return "No launches left this year."
    sites = open_sites(game, team)
    site = msg.get("site", sites[0])           # the best weather unless the engineer picks a site
    if site not in sites:
        return "You can't launch from there now."
    cost = team.launch_cost(idx)
    if cost > team.credits:
        return "Launching {} costs {} credits; you have {}.".format(module["name"], cost, team.credits)

    team.spend(cost)
    team.launches_left -= 1
    team.used_sites.add(site)
    team.row["made"] += 1
    fail_chance = min(MAX_FAIL_CHANCE, team.defect + team.year_fail + team.hidden_risk(idx) + game.weather[site]["risk"])
    team.year_fail = 0
    team.choices.pop("launch", None)          # the next module needs its own decision
    team.assembled.discard(idx)
    team.module_risk.pop(idx, None)
    team.special_in.pop(idx, None)
    team.inspected.pop(idx, None)
    team.build_seconds.pop(idx, None)
    failed = bool(fail_chance) and game.rng.random() * 100 < fail_chance
    # everyone on the team sees this, so it must not say how risky the build or the parts were
    team.last_launch = {"number": (team.last_launch["number"] if team.last_launch else 0) + 1, "ok": not failed, "module": idx, "site": site,
                        "weather": game.weather[site], "by": player, "cost": cost, "year": game.year, "at": game.clock(), "stage": team.stage + (not failed)}
    if failed:
        _launch_failed(game, team, module, fail_chance, site)
        factory.record_outcome(team, idx, "LOST at launch")
    else:
        factory.record_outcome(team, idx, "launched")
        _launch_succeeded(game, team, player, module, site)
    return None


def _launch_failed(game, team, module, fail_chance, site):
    team.reputation += REPUTATION_FAILED_LAUNCH
    team.change_wealth(-min(CEO_FAILURE_CLAWBACK, max(0.0, team.wealth)), "fines & clawbacks")
    team.add_log(game.year, "LAUNCH FAILURE! {} was lost after leaving {} ({}). Its parts must be bought and assembled "
                            "again.".format(module["name"], LAUNCH_SITES[site]["name"], game.weather[site]["name"].lower()))
    game.add_news("Launch failure: Team {} lost {}.".format(team.name, module["name"]))
    game.ilog("Launch failure team {} ({}%) {}".format(team.name, fail_chance, module["name"]))


def _launch_succeeded(game, team, player, module, site):
    team.stage += 1
    team.adjust_credits(LAUNCH_REWARD)
    team.reputation += REPUTATION_SAFE_LAUNCH
    team.change_wealth(CEO_LAUNCH_BONUS, "launch bonuses")
    team.add_log(game.year, "{} launched {} from {} - station stage {} of {}! The team earned {} credits.".format(
        player, module["name"], LAUNCH_SITES[site]["name"], team.stage, NUM_STAGES, LAUNCH_REWARD))
    game.add_news("Team {} launched {} (stage {}/{}).".format(team.name, module["short"], team.stage, NUM_STAGES))
    if team.stage == NUM_STAGES:
        game.team_finished(team)


def fault_found(team, idx):
    """Launch risk (%) that sending an inspected module back would remove; 0 if it is sound or hasn't been inspected."""
    found = team.inspected.get(idx)
    return found["fit"] + found["budget"] * (SUPPLIERS["budget"]["risk"] - SUPPLIERS["standard"]["risk"]) if found else 0


def inspect(game, team, player, msg):
    idx = int(msg.get("module", -1))
    if idx not in team.assembled:
        return "Only an assembled module can be inspected."
    if idx in team.inspected:
        return "That module has already been inspected."
    if team.credits < INSPECTION_COST:
        return "An inspection costs {} credit; you have {}.".format(INSPECTION_COST, team.credits)
    team.spend(INSPECTION_COST)
    team.inspected[idx] = {"fit": team.module_risk.get(idx, 0), "parts": team.parts_risk(idx), "budget": team.parts_from(idx)["budget"]}
    if not fault_found(team, idx):
        team.reputation += REPUTATION_CLEAN_INSPECTION
    elif idx not in team.faults_credited:      # once per module, or sending one back repeatedly would farm reputation
        team.faults_credited.add(idx)
        team.reputation += REPUTATION_FOUND_FAULT
    team.add_log(game.year, "{} inspected {} for {} credit.".format(player, MODULES[idx]["name"], INSPECTION_COST))
    return None


def send_back(game, team, player, msg):
    """Return a faulty module to the factory: it must be built again. Good parts go back in stock.

    Budget parts are scrapped, and their savings no longer count for the Finance Director.
    """
    idx = int(msg.get("module", -1))
    if idx not in team.assembled or not fault_found(team, idx):
        return "Only a module with a fault found by inspection can be sent back."
    team.assembled.discard(idx)
    team.module_risk.pop(idx, None)
    team.inspected.pop(idx, None)
    scrapped = team.return_parts(idx, scrap_budget=True)
    team.paid_total += scrapped * -SUPPLIERS["budget"]["price"]
    factory.record_outcome(team, idx, "sent back by inspection")
    team.add_log(game.year, "{} sent {} back to the factory to be rebuilt{}.".format(
        player, MODULES[idx]["name"], "; {} budget part(s) were scrapped".format(scrapped) if scrapped else ""))
    return None
