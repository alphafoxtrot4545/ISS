"""ISS event cards: one is drawn each year and applies to every team."""

# -----------------------------------------------------------------------------
# ISS EVENT CARDS (one shared deck: every team gets the same event in the same year)
# effects: credits (+/-), launches (+/-), launches_set (force value), part_delay
# (parts not yet available slip N years), part_cost / launch_cost (+/- per unit this
# year, minimum 1), lose_budget (this year's budget is not received),
# fail_risk (% added to the failure chance of your next launch this year)
# tone (worked out below): whether the page shows the event as good, bad or neutral news
# -----------------------------------------------------------------------------
EVENT_CARDS = [
    # (title, text, effects, copies in deck)
    ("Smooth Year", "No major setbacks this year. Keep building!", {}, 4),
    ("Congressional Budget Cut", "Congress trims the space budget. Lose 2 credits.", {"credits": -2}, 2),
    ("Supplemental Appropriation", "A supplemental funding bill passes. Gain 3 credits.", {"credits": 3}, 2),
    ("International Partner Contribution", "ESA and JAXA contribute funding. Gain 2 credits.", {"credits": 2}, 2),
    ("Launch Scrubbed - Weather", "Bad weather closes a launch window. Lose 1 launch this year.", {"launches": -1}, 2),
    ("Fleet Grounded", "A launch accident grounds the fleet for investigation (think Columbia, 2003). "
     "No launches this year.", {"launches_set": 0}, 1),
    ("Soyuz / Progress Support", "Your Russian partner offers an extra flight. Gain 1 launch this year.",
     {"launches": 1}, 2),
    ("Partner Funding Crisis", "A partner's money problems delay hardware (think Zvezda). Every part that is "
     "not yet available slips 1 year.", {"part_delay": 1}, 1),
    ("Supplier Price Increase", "Material shortages raise every part's price by 1 credit this year.",
     {"part_cost": 1}, 2),
    ("Manufacturing Efficiency", "Lean manufacturing lowers every part's price by 1 credit this year (minimum 1).",
     {"part_cost": -1}, 1),
    ("Launch Contract Discount", "Commercial competition lowers launch costs by 1 credit this year (minimum 1).",
     {"launch_cost": -1}, 1),
    ("Range Cost Overrun", "Range and propellant costs rise. Each launch costs 1 more credit this year.",
     {"launch_cost": 1}, 1),
    ("Government Shutdown", "A funding lapse freezes this year's allocation. You do not receive this year's budget.",
     {"lose_budget": True}, 1),
    ("Anomaly Under Investigation", "A sensor anomaly is still being investigated. Your next launch this year has "
     "an extra 30% chance of failure.", {"fail_risk": 30}, 1),
    ("Cost Audit", "Auditors find accounting overruns. Lose 1 credit.", {"credits": -1}, 1),
    ("Public Enthusiasm", "A spectacular spacewalk captures the public's imagination. Gain 1 credit.",
     {"credits": 1}, 1),
]

_BAD_WHEN_POSITIVE = {"part_delay", "part_cost", "launch_cost", "lose_budget", "fail_risk"}


def event_tone(effects):
    """"good", "bad" or "neutral" for a card's effects."""
    if not effects:
        return "neutral"
    if "launches_set" in effects:
        return "bad"
    key, value = next(iter(effects.items()))
    return "good" if (value > 0) != (key in _BAD_WHEN_POSITIVE) else "bad"
