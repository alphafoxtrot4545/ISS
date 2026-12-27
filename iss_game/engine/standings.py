"""Rankings: the race, each role, and the combined team score. Roles are only ever ranked against the same role."""
from __future__ import annotations

from ..data.rules import ROLES, TEAM_SCORE_FINISH_SHARE
from . import finance


def race_standings(game):
    return sorted(game.teams.values(),
                  key=lambda t: (0 if t.finished else 1, t.rank or 0, -t.stage, t.name.lower()))


def _places(scores):
    """{name: score, higher is better} -> {name: place}. Equal scores share a place."""
    places, prev, place = {}, None, 0
    for i, (name, score) in enumerate(sorted(scores.items(), key=lambda kv: kv[1], reverse=True), 1):
        if score != prev:
            place, prev = i, score
        places[name] = place
    return places


def role_score(game, team, role):
    """A role's score; higher is better in every role."""
    if role == "ceo":
        return round(team.wealth, 1)
    if role == "factory":                 # % of par speed over every finished build
        seconds = sum(b["seconds"] for b in team.builds)
        return round(100 * sum(b["par"] for b in team.builds) / max(1.0, seconds)) if team.builds else 0
    if role == "engineer":
        return team.reputation
    return finance.savings(team)


def role_places(game, role):
    """Team name -> place among human players of a role. AI players aren't ranked."""
    return _places({t.name: role_score(game, t, role) for t in game.teams.values() if t.roles[role]})


def role_standings(game, role):
    """Rows for one role's leaderboard: ranked humans first, then AI players with place None."""
    places = role_places(game, role)
    rows = [{"team": t.name, "name": t.label(role), "ai": t.roles[role] is None, "place": places.get(t.name),
             "score": role_score(game, t, role), "finished": t.finished} for t in game.teams.values()]
    return sorted(rows, key=lambda r: (r["ai"], r["place"] or 0, -r["score"], r["team"].lower()))


def _points(places):
    """First place = 100, last = 0, evenly spaced."""
    n = len(places)
    return {name: 100 * (n - place) / (n - 1) for name, place in places.items()} if n > 1 else {}


def team_scores(game):
    """Team name -> 0-100, blending finishing place with the team's average place across its human-held roles."""
    finish = _points(_places({t.name: (1, -t.finish_year) if t.finished else (0, t.stage)
                              for t in game.teams.values()}))
    roles = [_points(role_places(game, role)) for role in ROLES]
    scores = {}
    for name in game.teams:
        base = finish.get(name, 100)
        mine = [points[name] for points in roles if name in points]
        role_part = sum(mine) / len(mine) if mine else base
        scores[name] = round(TEAM_SCORE_FINISH_SHARE * base + (1 - TEAM_SCORE_FINISH_SHARE) * role_part)
    return scores
