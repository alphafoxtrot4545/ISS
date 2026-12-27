"""Debug mode (python iss_race.py --debug): one person plays a full team, seeing one player's page at a time.

The server only routes requests here when settings.debug is set, which the command line never does in the cloud.
"""
from __future__ import annotations

import json

from ..engine import boardroom

TEAM = "Debug"
RIVALS = ("Rival Rockets", "Red Star Works")      # played by AI, so there is someone to race and sabotage
PLAYERS = {"ceo": "Player 1", "finance": "Player 2", "factory": "Player 3", "engineer": "Player 4"}   # in turn order


def start_game(app):
    """Replace the current game with a started one that has a player in every role."""
    app.new_game()
    app.debug_tokens = {}
    for role, name in PLAYERS.items():
        sess, _ = app.game.join(name, TEAM)
        app.game.act(sess, {"type": "claim_role", "role": role})
        sess.streams += 1        # always online, or an AI would cover the players who aren't on screen
        app.debug_tokens[role] = sess.token
    for name in RIVALS:
        app.game.add_ai_team(name)
    app.game.start()


def entry_page(app, role):
    """Signs the browser in as the player with this role, then opens the normal student page."""
    if app.debug_tokens.get("ceo") not in app.game.sessions:
        start_game(app)
    token = app.debug_tokens.get(role) or app.debug_tokens["ceo"]
    return "<!DOCTYPE html><title>ISS Race debug</title><script>localStorage.setItem('issrace_token', {}); " \
           "location.replace('/');</script>".format(json.dumps(token))


def run(app, body):
    """Run one toolbar command. Returns a JSON-ready reply."""
    cmd, game = body.get("cmd"), app.game
    if cmd == "new":
        start_game(app)
        return {"ok": True}
    with game.lock:
        team = game.teams.get(TEAM)
        if game.phase != "playing" or team is None or team.finished:
            return {"error": "This game is over. Start a new debug game."}
        if cmd == "credits":
            team.adjust_credits(10)
        elif cmd == "launch":
            team.launches_left += 1
            team.launches_allowed += 1
            team.row["allowed"] = team.launches_allowed
        elif cmd == "card":
            if team.pending:
                return {"error": "There is already a boardroom decision to make."}
            while not team.pending:
                boardroom.deal_card(game, team)
        elif cmd == "years":
            for _ in range(5):
                if game.phase == "playing":
                    game.force_end_year()
        else:
            return {"error": "Unknown command."}
    game.changed()
    return {"ok": True}
