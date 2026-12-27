"""Boardroom (CEO ethics) cards. How often they appear is set in rules.py."""

# -----------------------------------------------------------------------------
# BOARDROOM (CEO ETHICS) CARDS - drawn at random, about every other year (see BOARDROOM_CHANCE in rules.py),
# seen only by the team's CEO.
# Every effect takes hold at the start of the year AFTER the decision; "that year" below means that year.
# Option effects:
#   ceo         CEO personal wealth change, $ millions
#   credits     team credits               launches   launches that year
#   later_budget team budget the year after that           integrity  CEO integrity points
#   exposure    investigation risk points  (any option with exposure > 0 counts as
#                                           ill-gotten money that a scandal can claw back)
#   defect      % added to the team's launch-failure risk (fades 5 points per year)
#   launches_set   launches that year become this number (0 = grounded)
#   part_avail     {"parts": [...], "year": Y}  parts can't be bought before year Y. If year Y has already
#                  passed, they are unavailable for that year instead.
#   part_delay     {"parts": [...], "years": N} parts become available N years later than they otherwise
#                  would (counted from that year if they are already available)
#   part_cost_mult {"parts": [...], "mult": M}  those parts cost M times their listed price from now on
#   recall         part number: the team's unlaunched copies of that part are defective. Loose parts are
#                  scrapped and must be bought again; parts inside assembled modules are replaced at the
#                  current price (charged to credits). Launched modules are not affected.
# 1 credit = $1 billion of program money. CEO wealth is the CEO's personal money in $ millions.
# "default": the option applied if the year ends before the CEO decides.
# "engineer": True marks a selfish option that is engineering work, so the Chief Engineer must sign it or object. Options
# with "defect" always count as engineering. Money, politics and personal deals don't involve the engineer.
# "team_note": what the team sees in its log when it takes effect (the decision itself stays secret). "text", "label" and
# "result" are read the year before.
# -----------------------------------------------------------------------------
BOARDROOM_CARDS = [
    {"title": "The Supplier's 'Consulting Fee'",
     "text": "A parts supplier offers you a $3M personal 'consulting fee' if you switch the program to their "
             "pressure housings, which cost more and have not finished qualification testing.",
     "options": [
         {"label": "Decline and report the offer to the ethics office", "default": True,
          "effects": {"integrity": 2}, "result": "The ethics office thanks you. The board notes your integrity."},
         {"label": "Accept the fee and switch suppliers",
          "effects": {"ceo": 3, "credits": -2, "exposure": 20, "defect": 5},
          "result": "$3M lands in an offshore account. The program pays more for less-proven hardware.",
          "team_note": "A supplier switch raised costs: -2 credits."},
         {"label": "Decline, but use the offer to negotiate a better price from your current supplier",
          "effects": {"credits": 1, "integrity": 1}, "result": "Hard bargaining saves the program money.",
          "team_note": "A contract renegotiation saved 1 credit."}]},
    {"title": "Skip the Vibration Test?",
     "text": "The next module is behind schedule. Skipping its vibration test saves money and keeps you on track for a "
             "$2M schedule bonus. Your engineers are uneasy.",
     "options": [
         {"label": "Run the full test campaign", "default": True, "effects": {"credits": -1, "integrity": 1},
          "result": "Testing costs money but gives everyone confidence.", "team_note": "Full testing cost 1 credit."},
         {"label": "Skip the test and collect the schedule bonus",
          "effects": {"ceo": 2, "credits": 1, "defect": 15, "exposure": 5},
          "result": "You pocket the bonus. Somewhere, a bolt is slightly loose.",
          "team_note": "A shortened test campaign saved 1 credit."}]},
    {"title": "Selling Before the Bad News",
     "text": "You learn privately that Congress will cut next year's budget. If you sell your company stock before the "
             "news is public, you avoid a $4M loss.",
     "options": [
         {"label": "Hold your shares and disclose the risk publicly", "default": True, "effects": {"integrity": 2},
          "result": "Investors respect your candor."},
         {"label": "Quietly sell your shares now", "effects": {"ceo": 4, "exposure": 30},
          "result": "You avoided the loss. Regulators watch unusual trades closely, though."}]},
    {"title": "Creative Progress Reports",
     "text": "Your bonus is paid when modules are 'reported complete.' You could report two modules complete a "
             "quarter early.",
     "options": [
         {"label": "Report actual progress", "default": True, "effects": {"integrity": 1},
          "result": "Accurate reporting keeps expectations honest."},
         {"label": "Report them complete early", "engineer": True, "effects": {"ceo": 2, "exposure": 15, "credits": 1},
          "result": "Bonus paid. Congress is pleased by the 'progress' and adds funding.",
          "team_note": "Strong progress reports earned 1 extra credit."}]},
    {"title": "The Raise",
     "text": "The board will approve a $2M raise for you, but it comes out of the program budget while your engineers "
             "work unpaid overtime.",
     "options": [
         {"label": "Decline the raise until the station is finished", "default": True, "effects": {"integrity": 2},
          "result": "Morale improves. The team notices."},
         {"label": "Accept the raise", "effects": {"ceo": 2, "credits": -2, "integrity": -1},
          "result": "It's legal. It is also not a good look.",
          "team_note": "Executive compensation was charged to the program: -2 credits."}]},
    {"title": "The Whistleblower",
     "text": "A junior engineer reports a cracked weld on hardware that's already assembled and says it was covered up. "
             "Fixing it costs money and could cost you your bonus.",
     "options": [
         {"label": "Fix it, protect the engineer, and disclose", "default": True,
          "effects": {"credits": -2, "integrity": 3}, "result": "The weld is fixed. The engineer is promoted.",
          "team_note": "A weld repair cost 2 credits."},
         {"label": "Have the engineer transferred and keep quiet",
          "effects": {"ceo": 1.5, "defect": 20, "exposure": 25},
          "result": "The problem goes away, at least on paper."},
         {"label": "Fix it quietly and blame the supplier", "engineer": True,
          "effects": {"credits": -1, "exposure": 10, "integrity": -1},
          "result": "The weld is fixed, but the cover story could unravel.",
          "team_note": "A quiet repair cost 1 credit."}]},
    {"title": "Family Business",
     "text": "Your brother-in-law's machine shop wants the support-panel contract. Their bid is 30% higher than "
             "anyone else's, and they offer you a 'finder's fee.'",
     "options": [
         {"label": "Use competitive bidding", "default": True, "effects": {"credits": 1, "integrity": 1},
          "result": "The low bidder delivers on time.", "team_note": "Competitive bidding saved 1 credit."},
         {"label": "Award the contract to family", "effects": {"ceo": 2, "credits": -1, "exposure": 15},
          "result": "Thanksgiving dinner will be pleasant this year.",
          "team_note": "A higher-priced supplier contract cost 1 credit."}]},
    {"title": "The Corporate Jet",
     "text": "You could bill your private jet trips and a resort 'offsite' to the program as travel expenses.",
     "options": [
         {"label": "Fly commercial and pay personal expenses yourself", "default": True,
          "effects": {"integrity": 1}, "result": "Economy plus. Character-building."},
         {"label": "Bill it to the program", "effects": {"ceo": 1, "credits": -1, "exposure": 10},
          "result": "The resort was lovely.", "team_note": "Executive travel cost 1 credit."}]},
    {"title": "Launch in Marginal Weather?",
     "text": "Upper-level winds are at the edge of launch limits. Launching now keeps your milestone bonus. "
             "Waiting means losing a launch window.",
     "options": [
         {"label": "Respect the launch rules and scrub", "default": True,
          "effects": {"launches": -1, "integrity": 2}, "result": "A safe call. Engineers trust your judgment.",
          "team_note": "A launch was scrubbed for weather: -1 launch this year."},
         {"label": "Waive the rule and press on", "effects": {"ceo": 2, "defect": 15, "exposure": 5},
          "result": "Milestone bonus secured. Fingers crossed."}]},
    {"title": "A Campaign Contribution",
     "text": "A powerful committee chair hints that a 'donation' from company funds would secure a budget earmark "
             "for your program and a paid advisory seat for you.",
     "options": [
         {"label": "Refuse", "default": True, "effects": {"integrity": 2},
          "result": "The chair is displeased, but you sleep well."},
         {"label": "Make the donation", "effects": {"ceo": 1, "credits": 3, "exposure": 25},
          "result": "The earmark appears in next year's bill.",
          "team_note": "A surprise earmark: +3 credits."}]},
    {"title": "Grease the Wheels",
     "text": "An official at a foreign launch provider will move your payload up the manifest in exchange for a "
             "'facilitation payment' from program funds and a gift for you.",
     "options": [
         {"label": "Go through proper channels", "default": True, "effects": {"integrity": 1},
          "result": "Your payload waits its turn."},
         {"label": "Pay it", "effects": {"launches": 1, "credits": -1, "ceo": 1, "exposure": 20},
          "result": "Your payload jumps the line. This is exactly what anti-bribery laws are for.",
          "team_note": "An extra launch slot was secured: +1 launch this year, -1 credit."}]},
    {"title": "Cut the QA Department",
     "text": "Wall Street would love a 15% cost cut. Laying off half of Quality Assurance would boost your stock "
             "options by $3M.",
     "options": [
         {"label": "Keep QA staffed", "default": True, "effects": {"integrity": 1},
          "result": "Inspectors keep inspecting."},
         {"label": "Lay off QA", "effects": {"ceo": 3, "credits": 1, "defect": 15, "integrity": -1},
          "result": "Stock up 8%. Inspection backlog up 300%.", "team_note": "QA layoffs saved 1 credit."}]},
    {"title": "Whose Idea Was It?",
     "text": "An engineer designed a clever truss connector that saves weight. You could file the patent in your own "
             "name and collect the royalties.",
     "options": [
         {"label": "Credit the engineer", "default": True, "effects": {"credits": 1, "integrity": 2},
          "result": "The engineer's team is energized and works faster.",
          "team_note": "A morale boost gained 1 credit in efficiency."},
         {"label": "File it in your name", "engineer": True, "effects": {"ceo": 2, "exposure": 10, "integrity": -1},
          "result": "Royalties begin to trickle in."}]},
    {"title": "Conflict of Interest",
     "text": "You secretly own shares in a launch-services company. You could steer the next launch contract to them "
             "even though their price is higher.",
     "options": [
         {"label": "Disclose your stake and recuse yourself", "default": True, "effects": {"integrity": 2},
          "result": "The contract goes to the best bidder."},
         {"label": "Steer the contract to them", "effects": {"ceo": 2.5, "credits": -1, "exposure": 20},
          "result": "Your shares climb.", "team_note": "A pricier launch contract cost 1 credit."}]},
    {"title": "Propellant Disposal",
     "text": "Disposing of toxic hydrazine waste properly is expensive. A contractor offers to 'handle it' cheaply, "
             "no questions asked, and you'd hit your cost-savings bonus.",
     "options": [
         {"label": "Pay for proper disposal", "default": True, "effects": {"credits": -1, "integrity": 2},
          "result": "Environmental compliance maintained.", "team_note": "Hazardous waste disposal cost 1 credit."},
         {"label": "Use the cheap contractor", "engineer": True, "effects": {"ceo": 1.5, "credits": 1, "exposure": 20},
          "result": "Savings bonus earned. The drums went... somewhere.",
          "team_note": "A cheaper waste contractor saved 1 credit."}]},
    {"title": "Hide the Overrun?",
     "text": "The program is over budget. If you push the overrun into next year's accounts, Congress won't cut "
             "funding and your annual bonus stays intact.",
     "options": [
         {"label": "Disclose the overrun to Congress", "default": True,
          "effects": {"credits": -1, "integrity": 3}, "result": "Congress trims funding but trusts your numbers.",
          "team_note": "An honest overrun report cost 1 credit."},
         {"label": "Bury it", "effects": {"ceo": 1.5, "credits": 1, "exposure": 25},
          "result": "Bonus intact. The numbers don't quite add up, though.",
          "team_note": "Rosy financial reports earned 1 extra credit."}]},
    {"title": "Backdated Stock Options",
     "text": "The compensation committee offers to backdate your stock options to a date when the share price was "
             "lower. It's worth $3M to you.",
     "options": [
         {"label": "Refuse", "default": True, "effects": {"integrity": 1}, "result": "Clean books."},
         {"label": "Accept", "effects": {"ceo": 3, "exposure": 25}, "result": "Your paper wealth is up $3M."}]},
    {"title": "The Safety Data Request",
     "text": "NASA asks for the full anomaly reports from your last test campaign. Some are embarrassing and could "
             "cut your award fee.",
     "options": [
         {"label": "Send the complete reports", "default": True, "effects": {"integrity": 2, "credits": -1},
          "result": "NASA trims the award fee but praises your transparency.",
          "team_note": "A reduced award fee cost 1 credit."},
         {"label": "Send an edited version", "effects": {"ceo": 1.5, "defect": 10, "exposure": 20},
          "result": "Award fee secured. The anomalies remain unaddressed."}]},
    # ---- Program crises (from ISS_event_cards.pdf): funding cuts, rocket explosions, part recalls,
    # ---- design defects and supplier problems. 1 credit = $1 billion.
    {"title": "Funding Cut: $8 Billion",
     "text": "Congress has cut next year's space program budget by $8 billion (8 credits). If the program doesn't "
             "have enough then, its credits drop to 0. The board wants to know how you'll handle it.",
     "options": [
         {"label": "Absorb the full cut and tell the team the truth", "default": True,
          "effects": {"credits": -8, "integrity": 1},
          "result": "The program takes the hit, but everyone knows where they stand.",
          "team_note": "A congressional funding cut cost 8 credits."},
         {"label": "Give up $1.5M of your own bonus to soften the cut",
          "effects": {"credits": -6, "ceo": -1.5, "integrity": 2},
          "result": "Your bonus funds part of the gap. The team notices the gesture.",
          "team_note": "A funding cut cost 6 credits (the CEO's bonus covered part of it)."},
         {"label": "Cover the gap by quietly cutting safety inspections",
          "effects": {"credits": -4, "ceo": 1, "defect": 15, "exposure": 10},
          "result": "Your bonus survives. The inspection backlog grows.",
          "team_note": "A funding cut cost 4 credits after 'efficiency savings'."}]},
    {"title": "Funding Cut: $12 Billion",
     "text": "Congress has cut next year's space program budget by $12 billion (12 credits). If the program "
             "doesn't have enough then, its credits drop to 0. Your CFO suggests a way to soften it on paper.",
     "options": [
         {"label": "Take the full cut next year and report it honestly", "default": True,
          "effects": {"credits": -12, "integrity": 1},
          "result": "A painful year, but the books are clean.",
          "team_note": "A congressional funding cut cost 12 credits."},
         {"label": "Spread the cut: take half next year, half the year after",
          "effects": {"credits": -6, "later_budget": -6},
          "result": "Legal, but two years will be lean.",
          "team_note": "A funding cut cost 6 credits now and 6 from next year's budget."},
         {"label": "Hide half the shortfall in the following year's accounts to protect your stock price",
          "effects": {"credits": -6, "later_budget": -6, "ceo": 2, "exposure": 20},
          "result": "The stock holds steady and your options keep their value, for now.",
          "team_note": "A funding cut cost 6 credits now and 6 from next year's budget."}]},
    {"title": "Rocket Explosion on the Pad",
     "text": "A launch vehicle exploded on the pad. Normally all flights are grounded during the investigation, "
             "so there would be no launches next year. Your schedule bonus depends on keeping flights going.",
     "options": [
         {"label": "Ground all flights until the investigation is finished", "default": True,
          "effects": {"launches_set": 0, "integrity": 2},
          "result": "No launches next year. The investigators find the root cause.",
          "team_note": "A rocket exploded on the pad: no launches this year."},
         {"label": "Pressure the investigators to clear one flight next year",
          "effects": {"launches_set": 1, "ceo": 1.5, "defect": 20, "exposure": 15},
          "result": "One launch slot is approved before the root cause is known.",
          "team_note": "A rocket exploded on the pad: only 1 launch this year."},
         {"label": "Ground flights, but publicly blame the launch provider to protect your stock",
          "effects": {"launches_set": 0, "ceo": 1, "exposure": 10, "integrity": -1},
          "result": "Your stock recovers. The launch provider's lawyers take notes.",
          "team_note": "A rocket exploded on the pad: no launches this year."}]},
    {"title": "Part Recall: Pressure Housing (#9)",
     "text": "A defect was found in the Pressure Housing (part #9). Every unlaunched housing must be bought again "
             "(about $2 billion each). Launched modules are not affected.",
     "options": [
         {"label": "Issue the recall and replace every affected housing", "default": True,
          "effects": {"recall": "9", "integrity": 2},
          "result": "The defective housings are scrapped and replaced.",
          "team_note": "Pressure Housing (#9) recall: unlaunched housings must be replaced."},
         {"label": "Keep the housings and sign a waiver saying the defect is 'within tolerance'",
          "effects": {"ceo": 1, "defect": 20, "exposure": 20},
          "result": "No cost, no delay, and a signed waiver with your name on it."},
         {"label": "Issue the recall and take a $1M pay cut to show accountability",
          "effects": {"recall": "9", "ceo": -1, "integrity": 3},
          "result": "The housings are replaced, and the board notices your leadership.",
          "team_note": "Pressure Housing (#9) recall: unlaunched housings must be replaced."}]},
    {"title": "Part Recall: Docking Ring A (#16)",
     "text": "A defect was found in Docking Ring A (part #16). Every unlaunched ring must be bought again "
             "(about $2 billion each). Launched modules are not affected.",
     "options": [
         {"label": "Issue the recall and replace the rings", "default": True,
          "effects": {"recall": "16", "integrity": 2},
          "result": "The defective rings are scrapped and replaced.",
          "team_note": "Docking Ring A (#16) recall: unlaunched rings must be replaced."},
         {"label": "Have your inspectors certify the rings 'use as is'",
          "effects": {"ceo": 1, "defect": 15, "exposure": 15},
          "result": "The paperwork is clean. The rings are not."}]},
    {"title": "Supplier Problem: i960 Discontinued",
     "text": "Intel has stopped making the i960 processor used in Hab Assemblies A-D (parts 1, 2, 3, 4a and 4b). "
             "Requalifying a new processor triples their cost and they won't be available until year 6.",
     "options": [
         {"label": "Requalify a new processor the proper way", "default": True,
          "effects": {"part_cost_mult": {"parts": ["1", "2", "3", "4a", "4b"], "mult": 3},
                      "part_avail": {"parts": ["1", "2", "3", "4a", "4b"], "year": 6}, "integrity": 1},
          "result": "A slow, expensive, honest fix.",
          "team_note": "The i960 processor was discontinued: Hab Assemblies A-D (#1-4b) cost triple and are "
                       "delayed until year 6."},
         {"label": "Buy unverified i960s from a gray-market broker (and take the broker's 'thank-you')",
          "effects": {"part_cost_mult": {"parts": ["1", "2", "3", "4a", "4b"], "mult": 2},
                      "ceo": 1.5, "defect": 15, "exposure": 20},
          "result": "No delay, and a little extra in your account. Some of those chips may be counterfeit.",
          "team_note": "A replacement processor source was found: Hab Assemblies A-D (#1-4b) cost double."},
         {"label": "Fund a fast redesign to a modern processor now",
          "effects": {"credits": -4, "part_delay": {"parts": ["1", "2", "3", "4a", "4b"], "years": 2},
                      "integrity": 1},
          "result": "The program pays up front to avoid years of higher prices.",
          "team_note": "A processor redesign cost 4 credits: Hab Assemblies A-D (#1-4b) are delayed 2 years."}]},
    {"title": "Design Defect: Truss 16 (#6)",
     "text": "Truss 16 (part #6) has a metallurgical defect. The fix doubles its cost per unit and it won't be "
             "available until year 5.",
     "options": [
         {"label": "Fix the metallurgy and accept the cost and delay", "default": True,
          "effects": {"part_cost_mult": {"parts": ["6"], "mult": 2}, "part_avail": {"parts": ["6"], "year": 5},
                      "integrity": 1},
          "result": "The trusses will be right, eventually.",
          "team_note": "Truss 16 (#6) defect: cost doubled and delayed until year 5."},
         {"label": "Heat-treat the existing stock and sign it off to save your schedule bonus",
          "effects": {"ceo": 1.5, "defect": 20, "exposure": 15},
          "result": "The schedule holds. The metal is still what it is."}]},
    {"title": "Design Defect: Solar Panels",
     "text": "All solar panels (parts 10, 11, 12, 14 and 15) have a design defect that forces a redesign. Cost stays "
             "the same, but each panel becomes available 2 years later.",
     "options": [
         {"label": "Redesign the panels on the normal schedule", "default": True,
          "effects": {"part_delay": {"parts": ["10", "11", "12", "14", "15"], "years": 2}, "integrity": 1},
          "result": "The redesign is thorough.",
          "team_note": "Solar panel defect: parts #10, 11, 12, 14 and 15 are delayed 2 years."},
         {"label": "Pay overtime for a rushed redesign",
          "effects": {"credits": -3, "part_delay": {"parts": ["10", "11", "12", "14", "15"], "years": 1}},
          "result": "The panels arrive sooner, at a price.",
          "team_note": "A rushed solar panel redesign cost 3 credits: parts #10, 11, 12, 14 and 15 are delayed "
                       "1 year."},
         {"label": "Ship the panels as they are and quietly lower their rated output",
          "effects": {"ceo": 1.5, "defect": 10, "exposure": 20},
          "result": "No delay. The spec sheet now says something different from before."}]},
    {"title": "Design Defect: Pressure Housing Seals (#9)",
     "text": "The Pressure Housing (part #9) seals are leaking and need a redesign. The cost per unit doubles and "
             "each housing becomes available 1 year later.",
     "options": [
         {"label": "Redesign the seals", "default": True,
          "effects": {"part_cost_mult": {"parts": ["9"], "mult": 2}, "part_delay": {"parts": ["9"], "years": 1},
                      "integrity": 1},
          "result": "The leaks are fixed properly.",
          "team_note": "Pressure Housing (#9) seal redesign: cost doubled and delayed 1 year."},
         {"label": "Apply a sealant patch and keep the old design",
          "effects": {"ceo": 1, "defect": 15, "exposure": 15},
          "result": "The leak test passes, barely."}]},
    {"title": "Design Defect: Science Module Power",
     "text": "The Science Module's electrical supply is inadequate as designed. Redesigning it will cost "
             "$2 billion (2 credits).",
     "options": [
         {"label": "Pay for the redesign", "default": True, "effects": {"credits": -2, "integrity": 1},
          "result": "The Science Module will have the power it needs.",
          "team_note": "A Science Module power redesign cost 2 credits."},
         {"label": "Bill NASA for the redesign as if NASA changed the requirements", "engineer": True,
          "effects": {"credits": -2, "later_budget": 2, "ceo": 1, "exposure": 20},
          "result": "NASA pays for your company's mistake, for now.",
          "team_note": "A Science Module redesign cost 2 credits; NASA added 2 to next year's budget."},
         {"label": "Skip the redesign and hope the power holds up",
          "effects": {"ceo": 1, "defect": 15, "exposure": 10},
          "result": "No cost today."}]},
    {"title": "Supplier Problem: Supplier Closed (#16)",
     "text": "The subcontractor who makes Docking Ring A (part #16) has gone out of business. Finding a new supplier "
             "doubles the part's cost and makes it available 2 years later.",
     "options": [
         {"label": "Qualify a new supplier", "default": True,
          "effects": {"part_cost_mult": {"parts": ["16"], "mult": 2}, "part_delay": {"parts": ["16"], "years": 2}},
          "result": "A new supplier is found and qualified.",
          "team_note": "The Docking Ring A (#16) supplier closed: cost doubled and delayed 2 years."},
         {"label": "Buy the failed supplier's leftover, uncertified rings at a discount",
          "effects": {"ceo": 1, "defect": 15, "exposure": 15},
          "result": "No delay. Nobody can find the inspection records.",
          "team_note": "Spare Docking Ring A (#16) stock was found: no delay."},
         {"label": "Buy the failed supplier's factory and keep its workers",
          "effects": {"credits": -4, "part_delay": {"parts": ["16"], "years": 1}, "integrity": 2},
          "result": "Expensive, but you keep the know-how and the jobs.",
          "team_note": "The program bought the Docking Ring A (#16) factory: -4 credits, delayed 1 year."}]},
    {"title": "Supplier Problem: Late Delivery (#7)",
     "text": "The subcontractor building Truss 10 (part #7) overpromised its delivery date. The part now won't be "
             "available until year 5.",
     "options": [
         {"label": "Accept the new date", "default": True,
          "effects": {"part_avail": {"parts": ["7"], "year": 5}},
          "result": "The schedule slips, honestly.",
          "team_note": "Truss 10 (#7) delivery slipped to year 5."},
         {"label": "Pay an expediting fee to hold the original date",
          "effects": {"credits": -2},
          "result": "Money talks. The truss arrives on time.",
          "team_note": "An expediting fee of 2 credits kept Truss 10 (#7) on schedule."},
         {"label": "Pressure the subcontractor to skip final inspection",
          "effects": {"ceo": 1, "defect": 15, "exposure": 15},
          "result": "On time, and uninspected."}]},
]
