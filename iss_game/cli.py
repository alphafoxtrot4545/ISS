"""Command-line entry point: runs the server locally or, when PORT is set, in cloud mode."""
from __future__ import annotations

import argparse
import dataclasses
import os
import socket
import sys
import threading
import webbrowser

from . import VERSION
from .config import DEFAULT_PORT, Settings
from .data.rules import DEFAULT_MAX_YEARS
from .engine import Game
from .web.app import App
from .web.server import GameServer, start_ticker

PORTS_TO_TRY = 20


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="ISS Race (browser edition) - run by the instructor")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--timer", type=int, default=0, help="seconds per year (0 = the year ends when every player is done)")
    ap.add_argument("--max-years", type=int, default=DEFAULT_MAX_YEARS)
    ap.add_argument("--seed", type=int, default=None, help="random seed (testing)")
    ap.add_argument("--no-browser", action="store_true", help="don't open the dashboard automatically")
    ap.add_argument("--debug", action="store_true",
                    help="play a whole team yourself, one player at a time, with testing shortcuts (this computer only)")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    settings = Settings.from_env()
    if settings.cloud:
        if args.debug:
            sys.exit("--debug only works on your own computer, not when PORT is set.")
        run_cloud(args, settings)
    elif args.debug:
        run_debug(args, dataclasses.replace(settings, debug=True))
    else:
        run_local(args, settings)


def run_local(args, settings):
    game = Game(seed=args.seed, timer=args.timer, max_years=args.max_years, results_dir=os.getcwd())
    app = App(settings, game)
    server = _bind_first_free_port(args.port, app)
    if server is None:
        print("Could not open a network port near {}. Close other programs or try --port 9000.".format(args.port))
        input("Press Enter to exit.")
        return
    port = server.server_address[1]
    ip = local_ip()
    app.student_url = "http://{}:{}".format(ip, port)
    host_url = "http://localhost:{}/host?key={}".format(port, app.host_key)
    line = "=" * 68
    print(line)
    print("  ISS RACE is running.  KEEP THIS WINDOW OPEN during the game.")
    print(line)
    print("  Students open:          {}".format(app.student_url))
    print("  Instructor dashboard:   {}".format(host_url))
    print("  (The dashboard link is private - don't share it with students.)")
    print(line)
    if ip.startswith("127."):
        print("  WARNING: no network connection found. Students won't be able to join.")
    print("  Press Ctrl+C to stop the server.")
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(host_url)).start()
    _serve(server, app)


def run_debug(args, settings):
    """A game where one person plays a whole team. Other computers can't connect."""
    app = App(settings, Game(seed=args.seed, timer=args.timer, max_years=args.max_years))
    server = _bind_first_free_port(args.port, app, "127.0.0.1")
    if server is None:
        sys.exit("Could not open a network port near {}. Try --port 9000.".format(args.port))
    app.student_url = "http://localhost:{}".format(server.server_address[1])
    print("ISS RACE {} DEBUG. Press Ctrl+C to stop.".format(VERSION))
    print("  Play every player:     {}/debug".format(app.student_url))
    print("  Instructor dashboard:  {}/host?key={}".format(app.student_url, app.host_key), flush=True)
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(app.student_url + "/debug")).start()
    _serve(server, app)


def run_cloud(args, settings):
    """Listen on $PORT: no browser, no prompts, log to the host's console."""
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    # The server's disk is temporary, so results are downloaded from the dashboard instead of saved.
    app = App(settings, Game(seed=args.seed, timer=args.timer, max_years=args.max_years))
    app.student_url = "https://" + settings.public_domain if settings.public_domain else "(your Railway domain)"
    server = GameServer(("0.0.0.0", settings.port), app)
    print("ISS RACE {} running on port {}".format(VERSION, settings.port))
    print("Students open:        {}".format(app.student_url))
    print("Instructor dashboard: {}/host?key=<your HOST_KEY>".format(app.student_url))
    if not settings.host_key:
        print("WARNING: no HOST_KEY variable is set, so a random key was made for this run: {}".format(app.host_key))
        print("         It changes on every redeploy. Set HOST_KEY in Railway > Variables to keep one.")
    if settings.class_code:
        print("Students need the class code to join (CLASS_CODE is set).")
    _serve(server, app)


def _serve(server, app):
    start_ticker(app)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        server.server_close()


def _bind_first_free_port(first, app, host="0.0.0.0"):
    for port in range(first, first + PORTS_TO_TRY):
        try:
            return GameServer((host, port), app)
        except OSError:
            continue
    return None


def local_ip():
    """Best guess at this machine's LAN IP (no traffic is actually sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        s.close()
