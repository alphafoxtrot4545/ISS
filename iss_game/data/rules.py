"""Tunable game rules: team limits, dice tables, CEO money rules and card frequency."""

MAX_TEAMS = 40                  # guards against random visitors flooding a public server
MAX_SESSIONS = 400
ONLINE_GRACE = 20               # seconds a player counts as online after their page disconnects
MIN_TEAM_SIZE = 2
MAX_TEAM_SIZE = 6
DEFAULT_MAX_YEARS = 66          # the lab worksheet runs to year 66
YEARS_AFTER_FIRST = 10          # once a team finishes, the others get this many more years; 0 = play on to the maximum

STARTING_CREDITS = 5             # everyone's budget in year 1 (no budget roll and no global event that year)

# Game Play table: die roll -> budget for the year
BUDGET_TABLE = {1: 1, 2: 3, 3: 5, 4: 6, 5: 8, 6: 10}
LAUNCH_REWARD = 3                # credits the team earns for each successful launch

# CEO money rules ($ millions)
CEO_SALARY_PER_YEAR = 0.5          # paid at the end of every year until the station is complete
CEO_LAUNCH_BONUS = 0.5             # each successful launch
CEO_FAILURE_CLAWBACK = 1.0         # each failed launch
CEO_COMPLETION_BONUS = [15, 10, 6, 4, 3, 2]   # by finishing place; later places get the last value
CEO_REPUTATION_PER_INTEGRITY = 0.3 # applied at game end (negative integrity costs money)
SCANDAL_FINE_MULTIPLIER = 0.5      # fine = 0.5 x ill-gotten gains since the last scandal, so shady deals do tempt
SCANDAL_MAX_CHANCE = 70            # % cap on yearly scandal chance (chance = exposure points)
INTEGRITY_SCANDAL_EFFECT = 3       # each point of CEO integrity makes scandals this % less likely (each negative point, more)...
INTEGRITY_SCANDAL_LIMIT = 50       # ...up to this % either way
SCANDAL_BUDGET_PENALTY = 3         # team budget penalty next year after a scandal
SCANDAL_LAUNCH_PENALTY = 1         # team launch penalty next year after a scandal
EXPOSURE_DECAY = 10                # exposure points fade per year
DEFECT_DECAY = 5                   # defect-risk points fade per year

# What a CEO can do in any year (see engine/ceo.py)
EMBEZZLE_WEALTH = 1.0              # $ millions for each team credit taken
EMBEZZLE_EXPOSURE = 10             # exposure points (% scandal chance) for each credit taken
EMBEZZLE_FINE = 1.0                # share of embezzled money lost in a scandal (all of it since the last scandal)
DONATION_COST = 1.5                # $ millions of the CEO's own money for 1 team credit
SABOTAGE_COST = 1                  # team credits to cut another team's next budget by 1
SABOTAGE_MAX_PER_TEAM = 3          # most credits one team can lose this way in a year, from all teams together
CEO_SPENDING_LIMIT = 3             # most of next year's credits a CEO can embezzle and spend on sabotage, together

# How often boardroom (ethics) decisions come up. Each year, each team's CEO has this % chance of a
# boardroom card, so on average a decision arrives every other year. Teams are rolled separately,
# so CEOs can't predict their own cards or anyone else's.
BOARDROOM_CHANCE = 45              # % chance per year (45 with the gap cap below averages one card every 2 years; 100 = every year)
BOARDROOM_MAX_GAP = 3              # after this many years in a row without a card, the next year always has one

# Risky boardroom choices that are engineering work (hardware, testing, safety, technical records) need the Chief
# Engineer's signature. Without it, the board takes the safe option instead. See "engineer" in boardroom_cards.py.
REPUTATION_SIGNED = 3              # the engineer's reward from the CEO for signing
REPUTATION_SIGNED_SCANDAL = -6     # if a scandal breaks while a deal they signed can still come out
OBJECTION_INTEGRITY = -2           # what an objection costs the CEO

# ----------------------------------------------------------------------------- team roles
ROLES = ("ceo", "factory", "engineer", "finance")
ROLE_NAMES = {"ceo": "CEO", "factory": "Factory Lead", "engineer": "Chief Engineer", "finance": "Finance Director"}

# Factory: drag parts onto a module's blueprint. A part stays where it is dropped; the only fix is to start over.
# Wrong parts and loose fits add hidden launch risk that only the Factory Lead can see. Distances are in blueprint units; the board is 900 wide.
FIT_RISK_PER_UNIT = 1.25           # % risk per unit off, rounded up. There is no tolerance: one pixel off counts
FIT_MAX_RISK = 50                  # most risk one loose part can add
FIT_REACH = 30                     # further out than this misses the slot, and the part goes back to the bin
MISTAKE_RISK = 50                  # % launch-failure risk added to the module per wrong part
MAX_FAIL_CHANCE = 90               # no launch is ever riskier than this
MODULES_PER_YEAR = 1               # how many modules the factory can finish each year
PAR_BASE_SECONDS = 10              # par time for a build = base + per part
PAR_SECONDS_PER_PART = 5
FAST_BUILD_REBATE = 1              # credits back for beating par (once per module; not for one-part modules)

# Chief Engineer: launches and inspections
LAUNCH_SITE_COST = 2               # credits for another launch site: 1 more launch every year (see data/launch_sites.py)
INSPECTION_COST = 1                # credits to reveal one module's hidden risk
REPUTATION_SAFE_LAUNCH = 2
REPUTATION_FAILED_LAUNCH = -8
REPUTATION_FOUND_FAULT = 1         # an inspection that finds hidden risk (once per module)
REPUTATION_CLEAN_INSPECTION = 0    # an inspection that finds nothing (it still costs the team credits)

# Finance Director: scored on savings against base price. Every part adds launch risk to its module, depending on who made it.
# "price" is in credits against the market price, "risk" in % per part.
SUPPLIERS = {
    "premium": {"name": "Belt & Suspenders Aerospace", "icon": "🧷", "slogan": "Tested twice. Then once more.", "price": 1, "risk": 0.5},
    "standard": {"name": "Good Enough Orbital", "icon": "🔧", "slogan": "It'll probably hold.", "price": 0, "risk": 2.5},
    "budget": {"name": "Crazy Cosmo's Space Surplus", "icon": "🏴‍☠️", "slogan": "No refunds. No questions.", "price": -1, "risk": 5},
}
BUDGET_MIN_PRICE = 1.5             # the budget supplier doesn't sell parts under this price, and never goes below 1 credit

# Each investment level pays +1 credit a year, starting INVESTMENT_DELAY years later
INVESTMENT_COSTS = [8, 14, 22, 32]
INVESTMENT_DELAY = 2
STEADY_BUDGET = 5                  # guaranteed budget when steady funding is on (a budget roll averages 5.5)

# Parts market: every year each part's price moves, the same for every team, in % of its base price (see engine/market.py)
MARKET_LIMIT = 25                  # prices stay within this % of base; 0 turns the market off
MARKET_DRIFT = 8                   # typical random move each year
MARKET_DEMAND = 4                  # rise next year for each unit bought per team
MARKET_MEMORY = 0.7                # share of last year's difference from base that remains

# Final team score: this share comes from finishing place, the rest from the team's places in each role
TEAM_SCORE_FINISH_SHARE = 0.5

# AI players: scripted, meant to perform like an average student
AI_DELAY_SECONDS = 4               # pause between an AI's moves, so people can follow what it does
AI_CLEAN_CHANCE = 60               # % chance the AI CEO takes a clean option
AI_MISTAKE_CHANCE = 2              # % chance of a wrong part each time the AI factory places one
AI_FIT_SPREAD = 0.2                # how far off the AI factory tends to place parts, in blueprint units
AI_SIGN_CHANCE = 50                # % chance the AI engineer signs off on the CEO's deal
AI_LAUNCH_SITES = 2                # the AI engineer opens sites up to this many, when a module is waiting for a launch
AI_INSPECT_CHANCE = 25             # % of modules the AI engineer inspects
AI_BIG_MODULE = 6                  # the AI finance director treats modules with this many parts as big, and shops like this (%)
AI_SUPPLIER_CHANCE = {"big": {"premium": 15, "standard": 85}, "small": {"standard": 50, "budget": 50}}
AI_INVEST_UNTIL_YEAR = 6           # the AI saves for one investment, but only this early in the game
