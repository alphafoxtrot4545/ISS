"""End-to-end tests against a real server on a free port."""
import json
import re
import threading
import unittest
import urllib.error
import urllib.request

from iss_game.config import Settings
from iss_game.engine import Game
from iss_game.web.app import App
from iss_game.web.server import GameServer


class WebTests(unittest.TestCase):
    def setUp(self):
        self.app = App(Settings(host_key="secret", class_code="ISS5"), Game(seed=1))
        self.server = GameServer(("127.0.0.1", 0), self.app)
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.base = "http://127.0.0.1:{}".format(self.server.server_address[1])

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def request(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + path, data), timeout=5) as r:
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode("utf-8")

    def post(self, path, **body):
        return json.loads(self.request(path, body)[1])

    def join(self, name="Ann", team="Red"):
        return self.post("/api/join", name=name, team=team, code="iss5")["token"]

    @staticmethod
    def next_event(stream):
        for line in stream:
            if line.startswith(b"data: "):
                return json.loads(line[6:])

    def test_a_whole_class_can_connect_at_once(self):
        self.assertGreaterEqual(self.server.request_queue_size, 128)

    def test_debug_mode_is_off_unless_asked_for(self):
        self.assertEqual(self.request("/debug")[0], 404)
        self.assertEqual(self.request("/api/debug", {"cmd": "credits"})[0], 404)
        self.app.settings = Settings(debug=True)
        self.assertEqual(self.request("/debug")[0], 200)
        team = self.app.game.teams["Debug"]
        self.assertEqual(len(set(team.roles.values()) - {None}), 4)
        for role, token in self.app.debug_tokens.items():
            self.assertIn(token, self.request("/debug?view=" + role)[1])
            self.assertEqual(json.loads(self.request("/api/me?token=" + token)[1])["name"], team.roles[role])
        credits = team.credits
        self.assertEqual(self.post("/api/debug", cmd="credits"), {"ok": True})
        self.assertEqual(team.credits, credits + 10)

    def test_pages_and_every_asset_they_use(self):
        seen, queue = set(), ["/", "/host?key=secret"]
        while queue:
            path = queue.pop()
            if path in seen:
                continue
            seen.add(path)
            status, text = self.request(path)
            self.assertEqual(status, 200, path)
            self.assertNotIn("/*DATA*/", text)
            queue += re.findall(r'(?:src|href)="(/static/[^"]+)"', text)
            for name in re.findall(r'from "(\.[^"]+)"', text):
                queue.append(urllib.request.urlparse(urllib.request.urljoin(self.base + path, name)).path)
        self.assertGreaterEqual(len(seen), 11)

    def test_static_cannot_reach_other_files(self):
        for path in ("/static/../server.py", "/static/%2e%2e/server.py", "/static/js"):
            self.assertEqual(self.request(path)[0], 404)

    def test_instructor_key_and_class_code(self):
        for path in ("/host", "/api/host/stream?key=x", "/api/host/report"):
            self.assertEqual(self.request(path)[0], 403)
        self.assertEqual(self.request("/api/host/cmd", {"cmd": "start"})[0], 403)
        self.assertIn("class code", self.post("/api/join", name="Ann", team="Red", code="no")["error"])

    def test_play_over_http(self):
        token = self.join()
        self.assertEqual(self.post("/api/host/cmd", key="secret", cmd="start"), {"ok": True})
        with urllib.request.urlopen(self.base + "/api/stream?token=" + token, timeout=5) as stream:
            self.assertEqual(self.next_event(stream)["year"], 1)
            self.post("/api/action", token=token, type="chat", text="hello")
            self.assertEqual(self.next_event(stream)["team"]["chat"], ["Ann: hello"])
        self.assertEqual(self.request("/api/action", {"token": "bad"})[0], 401)

    def test_dashboard_follows_new_game(self):
        self.join()
        with urllib.request.urlopen(self.base + "/api/host/stream?key=secret", timeout=5) as stream:
            self.assertEqual(len(self.next_event(stream)["teams"]), 1)
            self.post("/api/host/cmd", key="secret", cmd="new_game")
            self.assertEqual(self.next_event(stream)["teams"], [])

    def test_report_for_non_ascii_team_name(self):
        status, text = self.request("/api/report?token=" + self.join(team="\u5b87\u5b99"))
        self.assertEqual(status, 200)
        self.assertIn("\u5b87\u5b99", text)


if __name__ == "__main__":
    unittest.main()
