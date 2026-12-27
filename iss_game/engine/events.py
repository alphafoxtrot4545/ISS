"""Applies ISS event cards to a team."""
from __future__ import annotations

from ..data.components import PARTS


def apply_event(team, eff, year):
    if eff.get("credits"):
        team.adjust_credits(eff["credits"])
    if "launches_set" in eff:
        team.launches_allowed = team.launches_left = eff["launches_set"]
        team.grounded = True
    if eff.get("launches"):
        team.launches_allowed = max(0, team.launches_allowed + eff["launches"])
        team.launches_left = team.launches_allowed
    if eff.get("part_delay"):
        # every part not yet available slips
        for p in PARTS:
            if team.part_avail_year(p) > year:
                team.part_delay[p] = team.part_delay.get(p, 0) + eff["part_delay"]
    if eff.get("part_cost"):
        team.part_cost_mod += eff["part_cost"]
    if eff.get("launch_cost"):
        team.launch_cost_mod += eff["launch_cost"]
    if eff.get("lose_budget"):
        team.adjust_credits(-team.budget)
    if eff.get("fail_risk"):
        team.year_fail += eff["fail_risk"]
