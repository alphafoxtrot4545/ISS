"""JSON-ready snapshots of the game for each audience. Each role's private data must only go to
that role's player or the instructor; above all, module_risk (Factory Lead) and
who made the parts (Finance Director) must never reach anyone else on the team.

Call these while holding game.lock.
"""
from __future__ import annotations

from ..data.boardroom_cards import BOARDROOM_CARDS
from ..data.components import NUM_STAGES, PARTS
from ..data.rules import MAX_FAIL_CHANCE, ROLES, SUPPLIERS
from . import boardroom, ceo, engineering, factory, outlook
from .bots import covers
from .finance import next_investment_cost
from .formatting import risk_label
from .todo import todo
from .standings import race_standings, role_places, role_score, role_standings, team_scores


def _last_launch(game, t):
    """How the latest launch went and how many seconds ago it was."""
    return t.last_launch and {**t.last_launch, "age": game.clock() - t.last_launch["at"]}


def leaderboard(game):
    scores = team_scores(game)
    return [{"team": t.name, "members": len(t.members), "online": len(game.online_members(t)),
             "stage": t.stage, "finished": t.finished, "finish_year": t.finish_year, "rank": t.rank,
             "done": game.phase == "playing" and bool(game.online_members(t)) and not game.waiting_for(t), "score": scores[t.name]}
            for t in game.teams.values()]


def player_view(game, sess):
    """What one player sees, or None if their team is gone."""
    t = game.teams.get(sess.team)
    if t is None:
        return None
    mine = [r for r in ROLES if t.roles[r] == sess.player]
    view = {"type": "state", "phase": game.phase, "year": game.year, "last_year": game.last_year(), "closing": any(t.finished for t in game.teams.values()) and bool(game.years_after_first),
            "timer_left": game.timer_left(), "me": {"name": sess.player, "roles": mine, "todo": todo(game, t, sess.player)},
            "team": _team_view(game, t), "leaderboard": leaderboard(game),
            "standings": {r: role_standings(game, r) for r in ROLES}, "news": game.news[-60:]}
    for role in mine:
        view[role] = _ROLE_VIEWS[role](game, t)
    if game.phase == "over":
        view["final_report"] = game.final_report
    return view


def _members(game, team):
    online = set(game.online_members(team))
    return [{"name": m, "online": m in online, "roles": [r for r in ROLES if team.roles[r] == m]} for m in team.members]


def _team_view(game, t):
    return {
        "name": t.name, "ceo": t.label("ceo"), "roles": _role_holders(game, t), "members": _members(game, t),
        "credits": t.credits, "launches_left": t.launches_left, "launches_allowed": t.launches_allowed,
        "budget": t.budget, "funding": t.funding, "roll": t.roll, "sites": list(t.sites), "last_launch": _last_launch(game, t), "event": game.event if game.phase == "playing" else None, "inventory": t.inventory,
        "assembled": sorted(t.assembled), "building": t.build["module"] if t.build else None, "stage": t.stage,
        "done": sorted(t.done), "waiting_for": game.waiting_for(t) if game.phase == "playing" else [],
        "finished": t.finished, "finish_year": t.finish_year, "rank": t.rank,
        "part_avail": {p: t.part_avail_year(p) for p in PARTS},
        "part_cost": {p: t.part_cost(p) for p in PARTS}, "base_cost": {p: t.list_price(p) for p in PARTS},
        "launch_cost": [t.launch_cost(i) for i in range(NUM_STAGES)],
        "log": t.log[-80:], "chat": t.chat[-80:],
        "year_rows": t.worksheet_rows(),
    }


def _ceo_view(game, t):
    dilemma = proposal = None
    if t.pending and "proposal" in t.pending:
        card = BOARDROOM_CARDS[t.pending["card"]]
        proposal = {"title": card["title"], "label": card["options"][t.pending["proposal"]]["label"], "engineer": t.label("engineer")}
    elif t.pending:
        card = BOARDROOM_CARDS[t.pending["card"]]
        dilemma = {"id": t.pending["id"], "title": card["title"], "text": card["text"],
                   "options": [{"label": card["options"][i]["label"], "outlook": outlook.consequences(t, card["options"][i], game.year)}
                               for i in t.pending["order"]]}
    return {"wealth": round(t.wealth, 2), **_place(game, t, "ceo"),
            "breakdown": {k: round(v, 2) for k, v in t.breakdown.items()},
            "integrity": t.integrity, "integrity_effect": boardroom.integrity_effect(t.integrity), "scandals": t.scandals,
            "investigation_risk": risk_label(boardroom.scandal_chance(t.exposure, t.integrity)), "quality_risk": risk_label(t.defect),
            "dilemma": dilemma, "proposal": proposal, "moves": ceo.view(game, t), "last_result": t.last_result}


def _place(game, t, role):
    places = role_places(game, role)
    return {"place": places.get(t.name), "of": len(places), "score": role_score(game, t, role)}


def _factory_view(game, t):
    build = None
    if t.build:
        idx = t.build["module"]
        build = {"module": idx, "filled": {i: list(o) for i, o in t.build["filled"].items()},
                 "fit_risks": {i: factory.fit_risk(o) for i, o in t.build["filled"].items()}, "mistakes": t.build["mistakes"],
                 "restarts": t.build["restarts"], "risk": factory.build_risk(t.build), "bin": t.build["bin"],
                 "seconds": round(t.build_seconds[idx], 1), "running": factory.clock_running(game, t),
                 "done": factory.is_done(t.build), "par": factory.par_seconds(idx)}
    return {**_place(game, t, "factory"), "build": build, "buildable": factory.buildable(t),
            "built": factory.built_this_year(t), "skipped": t.choices.get("build") == "skip",
            "risks": {i: t.module_risk.get(i, 0) for i in t.assembled}}


def _engineer_view(game, t):
    review = None
    if t.pending and "proposal" in t.pending:
        card = BOARDROOM_CARDS[t.pending["card"]]
        signed, blocked = outlook.review(t, game.year)
        review = {"id": t.pending["id"], "title": card["title"], "text": card["text"], "ceo": t.label("ceo"),
                  "choice": card["options"][t.pending["proposal"]]["label"], "safe": boardroom.safe_option(t)["label"],
                  "signed": signed, "blocked": blocked}
    return {"review": review, "liable": list(t.signed), **_place(game, t, "engineer"), "known_risk": engineering.known_risk(t), "can_launch": engineering.can_launch(t), "weather": game.weather, "open_sites": engineering.open_sites(game, t) if game.weather else [],
            "held": t.choices.get("launch") == "hold", "inspected": dict(t.inspected)}


def _finance_view(game, t):
    return {**_place(game, t, "finance"), "investments": list(t.investments), "next_cost": next_investment_cost(t),
            "earned": t.income_earned, "choices": t.choices, "special": t.special,
            "supplier_cost": {s: {p: t.part_cost(p, s) for p in PARTS} for s in SUPPLIERS}, "price_history": {p: [y[p] for y in t.price_history] for p in PARTS},
            "parts_risks": {i: t.parts_risk(i) for i in t.special_in}}


_ROLE_VIEWS = {"ceo": _ceo_view, "factory": _factory_view, "engineer": _engineer_view, "finance": _finance_view}


def _role_holders(game, t):
    """Who plays each role, and whether an AI is playing it now (always or while its player is offline)."""
    return {r: {"player": t.roles[r], "ai": game.phase == "playing" and covers(game, t, r)} for r in ROLES}


def host_view(game):
    """The instructor dashboard, including hidden data."""
    scores = team_scores(game)
    teams = [{"team": t.name, "members": _members(game, t), "stage": t.stage, "credits": t.credits,
              "launches": "{}/{}".format(t.launches_left, t.launches_allowed),
              "status": _host_status(game, t), "roles": t.roles, "score": scores[t.name],
              "hidden_risk": min(MAX_FAIL_CHANCE, max(map(t.hidden_risk, t.assembled), default=0)), "wealth": round(t.wealth, 2),
              "integrity": t.integrity, "exposure": t.exposure, "defect": t.defect,
              "scandals": t.scandals, "finished": t.finished} for t in race_standings(game)]
    return {"phase": game.phase, "year": game.year, "event": game.event if game.phase == "playing" else None,
            "timer": game.timer, "max_years": game.max_years, "years_after_first": game.years_after_first, "last_year": game.last_year(),
            "timer_left": game.timer_left(), "teams": teams,
            "standings": {r: role_standings(game, r) for r in ROLES}, "news": game.news[-120:],
            "ilog": game.instructor_log[-300:], "players": sum(len(t.members) for t in game.teams.values()),
            "online": sum(1 for s in game.sessions.values() if s.online()),
            "final_report": game.final_report, "report_path": game.report_path}


def _host_status(game, t):
    if t.finished:
        return "DONE yr {} (#{})".format(t.finish_year, t.rank)
    if game.phase != "playing":
        return "-"
    if not game.online_members(t):
        return "offline"
    waiting = game.waiting_for(t)
    return "waiting for " + ", ".join(waiting) if waiting else "all done"
