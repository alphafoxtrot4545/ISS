"""HTTP server (standard library only). Live updates are pushed with server-sent events."""
from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .. import VERSION
from ..data.rules import MAX_TEAM_SIZE
from ..engine import reports, views
from . import debug, host_commands, pages

HTML = "text/html; charset=utf-8"
TEXT = "text/plain; charset=utf-8"
MAX_BODY_BYTES = 20000
PING_SECONDS = 15


class GameServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 256       # connections waiting to be accepted; the default of 5 drops some when a class joins at once

    def __init__(self, address, app):
        self.app = app
        super().__init__(address, Handler)

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):      # a browser leaving mid-reply is normal
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    server_version = "ISSRace/" + VERSION

    @property
    def app(self):
        return self.server.app

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in pages.STATIC_FILES:
            ctype, data = pages.STATIC_FILES[url.path]
            return self._send(200, data, ctype)
        route = GET_ROUTES.get(url.path)
        if route is None:
            return self._send(404, {"error": "not found"})
        return route(self, {k: v[0] for k, v in parse_qs(url.query).items()})

    def do_POST(self):
        body = self._body()
        route = POST_ROUTES.get(urlparse(self.path).path)
        if route is None:
            return self._send(404, {"error": "not found"})
        return route(self, body)

    # ------------------------------------------------------------- helpers
    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _download(self, text, filename):
        self._send(200, text, TEXT, {"Content-Disposition": 'attachment; filename="{}"'.format(filename)})

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
        except ValueError:
            n = 0
        if n <= 0 or n > MAX_BODY_BYTES:
            return {}
        try:
            obj = json.loads(self.rfile.read(n).decode("utf-8"))
            return obj if isinstance(obj, dict) else {}
        except ValueError:
            return {}

    def _session(self, token):
        """The live session for a token, or None."""
        game = self.app.game
        sess = game.sessions.get(token) if isinstance(token, str) else None
        return sess if sess and sess.team in game.teams else None

    def _unknown_session(self):
        self._send(401, {"error": "unknown session"})

    def _public_url(self):
        host = self.headers.get("X-Forwarded-Host") or self.headers.get("Host")
        if not self.app.settings.cloud or not host:
            return self.app.student_url
        proto = (self.headers.get("X-Forwarded-Proto") or "https").split(",")[0].strip()
        return "{}://{}".format(proto, host.split(",")[0].strip())

    def _stream(self, view, sess=None):
        """Push view(game) whenever the game changes, until it returns None or the client leaves."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        if sess:
            with self.app.game.lock:
                sess.streams += 1
                sess.touch()
            self.app.game.reap()
        last, team_name = None, sess.team if sess else None
        try:
            while True:
                version = self.app.game.wait_change(last, team_name, PING_SECONDS)
                if version == last:
                    payload = ": ping\n\n"
                else:
                    last = version
                    game = self.app.game       # re-read: "New Game" may have replaced it while waiting
                    with game.lock:
                        data = view(game)
                    if data is None:
                        break
                    payload = "data: " + json.dumps(data) + "\n\n"
                self.wfile.write(payload.encode("utf-8"))
                self.wfile.flush()
        except (OSError, ValueError):
            pass
        finally:
            if sess:
                with self.app.game.lock:
                    sess.streams = max(0, sess.streams - 1)
                    sess.touch()

    # ------------------------------------------------------- student routes
    def get_student_page(self, q):
        self._send(200, pages.student_page(self.app.settings), HTML)

    def get_teams(self, q):
        game = self.app.game
        with game.lock:
            teams = [{"name": t.name, "members": len(t.members), "full": len(t.members) >= MAX_TEAM_SIZE}
                     for t in game.teams.values()]
            phase = game.phase
        self._send(200, {"phase": phase, "teams": teams})

    def get_me(self, q):
        sess = self._session(q.get("token"))
        if not sess:
            return self._unknown_session()
        self._send(200, {"name": sess.player, "team": sess.team})

    def get_stream(self, q):
        sess = self._session(q.get("token"))
        if not sess:
            return self._unknown_session()
        self._stream(lambda game: views.player_view(game, sess) if game.sessions.get(sess.token) is sess else None,
                     sess)

    def get_team_report(self, q):
        sess = self._session(q.get("token"))
        if not sess:
            return self._unknown_session()
        game = self.app.game
        with game.lock:
            team = game.teams[sess.team]
            text = reports.team_report(game, team, sess.player)
        # header values must be latin-1, so keep only plain ASCII letters and digits
        safe = "".join(c for c in team.name if c.isascii() and c.isalnum()) or "team"
        self._download(text, "ISS_Race_{}_report.txt".format(safe))

    def post_join(self, body):
        code = self.app.settings.class_code
        if code and str(body.get("code", "")).strip().lower() != code.lower():
            return self._send(200, {"error": "That class code isn't right. Ask your instructor for it."})
        sess, err = self.app.game.join(body.get("name"), body.get("team"))
        if err:
            return self._send(200, {"error": err})
        self._send(200, {"token": sess.token, "name": sess.player, "team": sess.team})

    def post_action(self, body):
        sess = self._session(body.get("token"))
        if not sess:
            return self._send(401, {"error": "Your session has ended. Please join again.", "reset": True})
        err = self.app.game.act(sess, body)
        self._send(200, {"error": err} if err else {"ok": True})

    # --------------------------------------------------------- debug routes
    def get_debug(self, q):
        if not self.app.settings.debug:
            return self._send(404, {"error": "not found"})
        self._send(200, debug.entry_page(self.app, q.get("view")), HTML)

    def post_debug(self, body):
        if not self.app.settings.debug:
            return self._send(404, {"error": "not found"})
        self._send(200, debug.run(self.app, body))

    # ---------------------------------------------------- instructor routes
    def get_host_page(self, q):
        if not self.app.key_ok(q.get("key")):
            return self._send(403, "<h2>Wrong or missing instructor key.</h2><p>Open /host?key=YOUR_HOST_KEY "
                                   "(the HOST_KEY variable you set on Railway).</p>", HTML)
        self._send(200, pages.host_page(self.app.settings, self.app.host_key, self._public_url()), HTML)

    def get_host_stream(self, q):
        if not self.app.key_ok(q.get("key")):
            return self._send(403, {"error": "bad key"})
        self._stream(views.host_view)

    def get_host_report(self, q):
        if not self.app.key_ok(q.get("key")):
            return self._send(403, {"error": "bad key"})
        game = self.app.game
        with game.lock:
            text = game.final_report or reports.final_report(game)
        self._download(text, "ISS_Race_Results.txt")

    def post_host_command(self, body):
        if not self.app.key_ok(body.get("key")):
            return self._send(403, {"error": "bad key"})
        self._send(200, host_commands.run(self.app, body))

    def get_favicon(self, q):
        self._send(204, "")


GET_ROUTES = {
    "/": Handler.get_student_page,
    "/index.html": Handler.get_student_page,
    "/host": Handler.get_host_page,
    "/debug": Handler.get_debug,                # --debug only
    "/favicon.ico": Handler.get_favicon,
    "/api/teams": Handler.get_teams,
    "/api/me": Handler.get_me,
    "/api/stream": Handler.get_stream,
    "/api/report": Handler.get_team_report,
    "/api/host/stream": Handler.get_host_stream,
    "/api/host/report": Handler.get_host_report,
}
POST_ROUTES = {
    "/api/join": Handler.post_join,
    "/api/action": Handler.post_action,
    "/api/host/cmd": Handler.post_host_command,
    "/api/debug": Handler.post_debug,           # --debug only
}


def start_ticker(app):
    """Run the game clock in the background."""
    threading.Thread(target=_tick_forever, args=(app,), daemon=True).start()


def _tick_forever(app):
    last_push = 0
    while True:
        time.sleep(1)
        try:
            game = app.game
            game.tick()
            if game.timer and game.phase == "playing" and time.time() - last_push >= 5:
                last_push = time.time()
                game.changed()
        except Exception as e:  # keep the clock alive no matter what
            print("ticker error:", e)
