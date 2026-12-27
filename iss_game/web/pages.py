"""Loads templates and static files, and fills in each page's data."""
from __future__ import annotations

import json
from pathlib import Path

from ..data.blueprints import BLUEPRINTS, BOARD_HEIGHT, BOARD_WIDTH, SHAPES
from ..data.components import MODULES, NUM_STAGES, PART_ORDER, PARTS
from ..data.launch_sites import LAUNCH_SITES
from ..data.rules import (BUDGET_MIN_PRICE, BUDGET_TABLE, FIT_REACH, INSPECTION_COST, INVESTMENT_DELAY, LAUNCH_REWARD, LAUNCH_SITE_COST, MAX_TEAM_SIZE, MIN_TEAM_SIZE,
                          STARTING_CREDITS, STEADY_BUDGET, SUPPLIERS)
from ..engine.formatting import YEAR_COLUMNS

_HERE = Path(__file__).resolve().parent
_CONTENT_TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}

# Everything is read once at startup. Serving only from this dict means a URL can never reach other files.
_TEMPLATES = {p.name: p.read_text(encoding="utf-8") for p in (_HERE / "templates").glob("*.html")}
STATIC_FILES = {"/static/" + p.relative_to(_HERE / "static").as_posix(): (_CONTENT_TYPES[p.suffix], p.read_bytes())
                for p in (_HERE / "static").rglob("*") if p.suffix in _CONTENT_TYPES}


def _render(template, data):
    # "<" is escaped so the data can't close the <script> tag it sits in
    return _TEMPLATES[template].replace("/*DATA*/", json.dumps(data).replace("<", "\\u003c"))


def student_page(settings):
    return _render("student.html", {
        "parts": PARTS, "partOrder": PART_ORDER, "modules": MODULES, "stages": NUM_STAGES,
        "minTeam": MIN_TEAM_SIZE, "maxTeam": MAX_TEAM_SIZE, "columns": YEAR_COLUMNS,
        "debug": settings.debug, "needCode": bool(settings.class_code),
        "blueprints": BLUEPRINTS, "shapes": SHAPES, "board": {"width": BOARD_WIDTH, "height": BOARD_HEIGHT},
        "fitReach": FIT_REACH, "startingCredits": STARTING_CREDITS, "inspectionCost": INSPECTION_COST, "launchReward": LAUNCH_REWARD, "investmentDelay": INVESTMENT_DELAY, "steadyBudget": STEADY_BUDGET,
        "budgetRoll": {"low": min(BUDGET_TABLE.values()), "high": max(BUDGET_TABLE.values()),
                       "average": sum(BUDGET_TABLE.values()) / len(BUDGET_TABLE)},
        "launchSites": LAUNCH_SITES, "launchSiteCost": LAUNCH_SITE_COST, "suppliers": SUPPLIERS, "budgetMinPrice": BUDGET_MIN_PRICE})


def host_page(settings, host_key, url):
    return _render("host.html", {
        "key": host_key, "url": url, "code": settings.class_code, "cloud": settings.cloud,
        "minTeam": MIN_TEAM_SIZE, "stages": NUM_STAGES})
