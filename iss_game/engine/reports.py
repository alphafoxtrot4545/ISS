"""Plain-text reports: the final results and each team's own report."""
from __future__ import annotations

import datetime
import os

from ..data.components import MODULES, NUM_STAGES
from ..data.discussion import ETHICS_DISCUSSION
from ..data.rules import ROLE_NAMES, ROLES
from . import ceo
from .finance import savings
from .formatting import format_year_table, money
from .standings import race_standings, role_standings, team_scores


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def final_report(game):
    L = ["ISS RACE - FINAL RESULTS   ({})".format(_now()),
         "Based on the ISS Construction Lab (c) 2008 Charles Hannon",
         "Years played: {}   Teams: {}".format(game.year, len(game.teams)),
         "",
         "ISS RACE STANDINGS (fewest years wins; ties go to the team that finished first)"]
    for i, t in enumerate(race_standings(game), 1):
        status = "COMPLETED in year {}".format(t.finish_year) if t.finished else \
            "not finished - stage {}/{}".format(t.stage, NUM_STAGES)
        L.append("  {}. {:<20} {}   members: {}".format(i, t.name, status, ", ".join(t.members)))
    scores = team_scores(game)
    L += ["", "TEAM SCORES (finishing place combined with places in each role; AI players don't count)"]
    for name, score in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0].lower())):
        L.append("  {:>3}  {}".format(score, name))
    for role in ROLES:
        L += ["", "BEST {} (by {})".format(ROLE_NAMES[role].upper(), _SCORE_LABELS[role][0])]
        for r in role_standings(game, role):
            L.append("  {:<3} {:<20} (team {:<14}) {:>12}".format(
                "AI" if r["ai"] else "{}.".format(r["place"]), r["name"], r["team"], _SCORE_LABELS[role][1](r["score"])))
    L.append("")
    for t in race_standings(game):
        L += _team_section(t)
    L += ["=" * 100, "DISCUSSION",
          "  Answer the Discussion questions in your lab handout, plus these ethics questions:"]
    L += ["  E{}. {}".format(i, q) for i, q in enumerate(ETHICS_DISCUSSION, 1)]
    return "\n".join(L) + "\n"


_SCORE_LABELS = {
    "ceo": ("personal wealth", money),
    "factory": ("assembly speed; 100% is par", "{}%".format),
    "engineer": ("reputation", "{:+d}".format),
    "finance": ("savings against list price", "{:.1f}%".format),
}


def _team_section(t):
    L = ["=" * 100,
         "TEAM {}   Members: {}".format(t.name, ", ".join(t.members)),
         _roles_line(t),
         "-" * 100,
         format_year_table(t.year_rows),
         "",
         "Event cards drawn: " + "; ".join("Y{} {}".format(y, e) for y, e in t.events_seen),
         "",
         "CEO boardroom decisions (now revealed):"]
    for d in t.decisions:
        L.append("  Y{:<3} {:<34} -> {}{}{}".format(
            d["year"], d["card"], d["choice"],
            ("   [ETHICAL RISK]" if d["shady"] else "") + ("   ({})".format(d["review"]) if d.get("review") else ""),
            ("   (board default, CEO did not decide)" if d["auto"] else "") + ("" if d["in_effect"] else "   (never took effect)")))
    L += ["CEO wealth: {}   (integrity {:+d}, scandals {})".format(
              "; ".join("{} {}".format(k, money(v)) for k, v in t.breakdown.items() if abs(v) > 0.001),
              t.integrity, t.scandals), ceo.summary(t),
          "", "Factory builds (hidden risk now revealed):"]
    for b in t.builds:
        L.append("  Y{:<3} {:<22} {:>4}s (par {}s)   hidden risk: fit {:>2}%, parts {:>4}%   restarts {}   {}   by {}".format(
            b["year"], MODULES[b["module"]]["name"], round(b["seconds"]), b["par"], b["risk"], b["parts_risk"], b["restarts"],
            b["outcome"], b["by"]))
    L += ["", "Finance: paid {} credits for parts with a base price of {} ({:.1f}% saved). {} investment(s) earned {} credits.".format(
        t.paid_total, t.list_total, savings(t), len(t.investments), t.income_earned), ""]
    return L


def _roles_line(t):
    return "Roles: " + ", ".join("{} {}".format(ROLE_NAMES[r], t.roles[r] or "(AI)") for r in ROLES)


def team_report(game, t, who=""):
    L = ["ISS RACE - TEAM REPORT", "Team: {}".format(t.name), "Members: {}".format(", ".join(t.members)),
         _roles_line(t),
         "Saved by: {}   {}".format(who, _now()),
         "Station stage: {}/{}{}".format(t.stage, NUM_STAGES, "   COMPLETED in year {} (place {})".format(
             t.finish_year, t.rank) if t.finished else ""), ""]
    L += [format_year_table(t.worksheet_rows()), "", "TEAM LOG"] + t.log
    if game.final_report:
        L += ["", "=" * 100, game.final_report]
    return "\n".join(L) + "\n"


def save_report(text, directory):
    """Write the final report to a timestamped file. Returns its path, or None if it can't be written."""
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.abspath(os.path.join(directory, "ISS_Race_Results_{}.txt".format(stamp)))
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        return None
    return path
