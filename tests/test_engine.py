"""Engine tests. Run with: python -m unittest"""
import unittest

from iss_game.data.boardroom_cards import BOARDROOM_CARDS
from iss_game.data.components import MODULES, NUM_STAGES, PARTS
from iss_game.data.blueprints import BLUEPRINTS, BOARD_HEIGHT, BOARD_WIDTH
from iss_game.data.event_cards import EVENT_CARDS, event_tone
from iss_game.data.launch_sites import FIRST_SITE, WEATHER
from iss_game.data.rules import CEO_SPENDING_LIMIT, DONATION_COST, LAUNCH_REWARD, LAUNCH_SITE_COST, MARKET_DEMAND, MAX_FAIL_CHANCE, MISTAKE_RISK, OBJECTION_INTEGRITY, REPUTATION_SIGNED, REPUTATION_SIGNED_SCANDAL, ROLES, SCANDAL_MAX_CHANCE, STARTING_CREDITS, SUPPLIERS
from iss_game.engine import Game, boardroom, factory, orders, outlook, reports, standings, views
from iss_game.engine.events import apply_event
from iss_game.engine.market import Market


def new_game(*players, seed=1):
    game = Game(seed=seed)
    return game, [game.join(name, team)[0] for name, team in players]


def full_team(seed=1, clock=None):
    """One team with a different player in each role, already playing."""
    game = Game(seed=seed, **({"clock": clock} if clock else {}))
    crew = {}
    for role in ROLES:
        crew[role] = game.join(role.title(), "Red")[0]
        assert game.act(crew[role], {"type": "claim_role", "role": role}) is None
    game.start()
    team = game.teams["Red"]
    team.pending = None
    return game, team, crew


def build(game, team, sess, idx, mistakes=0):
    """Assemble a module by hand, forcing in some wrong parts first."""
    team.row["assembled"].clear()            # these tests build more than one module a year
    assert game.act(sess, {"type": "start_build", "module": idx}) is None
    slots = BLUEPRINTS[idx]
    wrong = next(p for p in team.build["bin"] if p != slots[0]["part"]) if mistakes else None
    for _ in range(mistakes):
        assert "doesn't fit" in game.act(sess, {"type": "place", "slot": 0, "part": wrong, "dx": 0, "dy": 0})
    for i, s in enumerate(slots):
        assert game.act(sess, {"type": "place", "slot": i, "part": s["part"], "dx": 0, "dy": 0}) is None
    if not mistakes:
        assert game.act(sess, {"type": "ship"}) is None


class DataTests(unittest.TestCase):
    def test_modules_use_known_parts(self):
        for module in MODULES:
            self.assertLessEqual(set(module["parts"]), set(PARTS), module["name"])

    def test_every_boardroom_card_has_one_default(self):
        for card in BOARDROOM_CARDS:
            self.assertEqual(sum(bool(o.get("default")) for o in card["options"]), 1, card["title"])


class LobbyTests(unittest.TestCase):
    def test_team_names_ignore_case(self):
        game, _ = new_game(("Ann", "Red"), ("Bob", "red"))
        self.assertEqual(list(game.teams), ["Red"])
        self.assertEqual(game.teams["Red"].members, ["Ann", "Bob"])

    def test_team_size_limit(self):
        game, _ = new_game(*[("P%d" % i, "Red") for i in range(6)])
        self.assertIn("full", game.join("P7", "Red")[1])

    def test_no_new_teams_after_start(self):
        game, _ = new_game(("Ann", "Red"))
        game.start()
        self.assertIn("already started", game.join("Bob", "Blue")[1])
        self.assertIsNone(game.join("Bob", "Red")[1])

    def test_every_role_has_a_view_in_every_phase(self):
        game, (ann,) = new_game(("Ann", "Red"))
        for role in ROLES:
            game.act(ann, {"type": "claim_role", "role": role})
        for change in (lambda: None, game.start, game.force_end_year, game.end_game):
            change()
            view = views.player_view(game, ann)
            self.assertTrue(all(role in view for role in ROLES))
            views.host_view(game)


class PlayTests(unittest.TestCase):
    def setUp(self):
        self.game, (self.ceo, self.crew) = new_game(("Ann", "Red"), ("Bob", "Red"))
        for role in ROLES:
            self.game.act(self.ceo, {"type": "claim_role", "role": role})
        self.game.start()
        self.team = self.game.teams["Red"]
        self.team.choices = {"supplier": "standard", "budget": "roll", "invest": "pass"}

    def test_build_whole_station(self):
        self.game.rng.random = lambda: .999                # no launch fails
        self.game.year = 10                  # every part is available
        self.team.credits = 1000
        self.team.launches_left = NUM_STAGES
        self.team.year_fail = 0
        self.team.pending = None
        for i in range(NUM_STAGES):
            self.assertIsNone(self.game.act(self.ceo, {"type": "buy_module", "module": i}))
            build(self.game, self.team, self.ceo, i)
            self.assertIsNone(self.game.act(self.ceo, {"type": "launch", "module": i}))
        self.assertTrue(self.team.finished)
        self.assertEqual(self.game.phase, "over")
        self.assertIn("COMPLETED in year 10", self.game.final_report)

    def test_rejects_bad_actions(self):
        for msg in ({}, {"type": "nope"}, {"type": ["buy"]}, {"type": "buy", "part": "99"},
                    {"type": "launch", "module": "x"}, {"type": "launch", "module": 5}):
            self.assertIsNotNone(self.game.act(self.ceo, msg), msg)

    def test_only_ceo_sees_and_decides(self):
        while not self.team.pending:
            boardroom.deal_card(self.game, self.team)
        msg = {"type": "decide", "id": self.team.pending["id"], "option": 0}
        self.assertNotIn("ceo", views.player_view(self.game, self.crew))
        self.assertIsNotNone(views.player_view(self.game, self.ceo)["ceo"]["dilemma"])
        self.assertIn("Only your CEO", self.game.act(self.crew, msg))
        self.assertIsNone(self.game.act(self.ceo, msg))
        self.assertIsNone(self.team.pending)

    def test_the_team_never_waits_for_the_ceo(self):
        while not self.team.pending:
            boardroom.deal_card(self.game, self.team)
        self.team.credits, self.team.part_delay = 100, {}
        self.assertIsNone(self.game.act(self.ceo, {"type": "buy", "part": "9"}))
        self.assertIsNone(self.game.act(self.ceo, {"type": "invest"}))
        self.assertIn("boardroom decision", self.game.act(self.ceo, {"type": "done"}))      # but the year does
        self.game.act(self.ceo, {"type": "decide", "id": self.team.pending["id"], "option": 0})
        self.assertIsNone(self.game.act(self.ceo, {"type": "done"}))

    def test_an_ai_ceo_still_decides_when_the_year_ends_first(self):
        self.game.set_role("Red", "ceo", None)
        self.team.pending = {"id": "x", "card": 0, "order": [0, 1, 2]}
        self.game.force_end_year()
        self.assertEqual([(d["year"], d["auto"]) for d in self.team.decisions], [(1, False)])

    def test_year_ends_when_all_teams_ready(self):
        self.team.pending = None
        self.game.set_role("Red", "factory", "Bob")
        self.assertIsNone(self.game.act(self.crew, {"type": "done"}))
        self.assertIsNone(self.game.act(self.crew, {"type": "done", "on": False}))      # changed their mind
        self.game.act(self.ceo, {"type": "done"})
        self.assertEqual((self.game.year, self.game.waiting_for(self.team)), (1, ["Bob"]))
        self.game.act(self.crew, {"type": "done"})
        self.assertEqual((self.game.year, self.team.done), (2, set()))

    def test_players_without_a_role_do_not_hold_up_the_year(self):
        self.team.pending = None
        self.game.act(self.ceo, {"type": "done"})
        self.assertEqual(self.game.year, 2)


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.game, self.sessions = new_game(*[("P%d" % i, "Team%d" % (i % 3)) for i in range(9)])
        self.game.start()

    def drop(self, sessions):
        for s in sessions:
            s.last_seen = 0
        self.game.reap()

    def test_year_waits_when_everyone_drops_at_once(self):
        self.drop(self.sessions)
        self.assertEqual(self.game.year, 1)

    def test_year_waits_when_everyone_drops_one_by_one(self):
        for s in self.sessions:
            self.drop([s])
        self.assertEqual(self.game.year, 1)

    def test_play_resumes_after_everyone_reconnects(self):
        self.drop(self.sessions)
        for s in self.sessions:
            s.touch()
        self.game.reap()
        for t in self.game.teams.values():
            t.pending = None
        for s in self.sessions:
            self.assertIsNone(self.game.act(s, {"type": "done"}))
        self.assertEqual(self.game.year, 2)

    def test_offline_team_does_not_block_the_others(self):
        for t in self.game.teams.values():
            t.pending = None
        for s in [s for s in self.sessions if s.team != "Team2"]:
            self.game.act(s, {"type": "done"})
        self.assertEqual(self.game.year, 1)
        self.drop([s for s in self.sessions if s.team == "Team2"])
        self.assertEqual(self.game.year, 2)


class OutlookTests(unittest.TestCase):
    def setUp(self):
        self.game, self.team, self.crew = full_team()
        self.game.year = 4

    def test_every_option_of_every_card_is_explained_and_changes_nothing(self):
        before = (dict(self.team.part_delay), dict(self.team.part_cost_mult), self.team.credits, dict(self.team.inventory))
        for card in BOARDROOM_CARDS:
            for option in card["options"]:
                lines = outlook.consequences(self.team, option, 4)
                self.assertTrue(lines and all(l["text"] for l in lines))
                self.assertEqual("If caught" in str(lines), option.get("effects", {}).get("exposure", 0) > 0)
        self.assertEqual((self.team.part_delay, self.team.part_cost_mult, self.team.credits, self.team.inventory), before)

    def test_odds_and_fine_match_the_rules(self):
        self.assertEqual([outlook.scandal_odds(x) for x in (0, 10, 25, 200)][:3], [(0, 0), (10, 10), (25, 39)])
        self.assertEqual(outlook.scandal_odds(200)[0], SCANDAL_MAX_CHANCE)
        self.team.exposure, self.team.ill_gotten, self.team.defect = 15, 2.0, 5
        text = str(outlook.consequences(self.team, {"effects": {"ceo": 4, "exposure": 10, "defect": 10}}, 4))
        for expected in ("15% chance at the end of next year (up from 5%)", "19% chance", "fined $3.0M", "10% in all"):
            self.assertIn(expected, text)

    def test_integrity_changes_the_odds_up_to_a_limit(self):
        self.assertEqual([boardroom.scandal_chance(20, i) for i in (0, 10, -10, 40, -40)], [20, 14, 26, 10, 30])
        self.assertEqual(boardroom.scandal_chance(0, -40), 0)
        self.team.integrity = 10
        text = str(outlook.consequences(self.team, {"effects": {"ceo": 1, "exposure": 20}}, 4))
        self.assertIn("14% chance at the end of next year", text)
        self.assertIn("scandals become 6% less likely", str(outlook.consequences(self.team, {"effects": {"integrity": 2}}, 4)))
        self.team.exposure, self.game.rng.random = 20, lambda: .15
        boardroom.check_scandal(self.game, self.team)
        self.assertEqual(self.team.scandals, 0)
        self.team.exposure, self.team.integrity = 20, 0
        boardroom.check_scandal(self.game, self.team)
        self.assertEqual(self.team.scandals, 1)

    def test_only_the_ceo_sees_it(self):
        while not self.team.pending:
            boardroom.deal_card(self.game, self.team)
        for role in ROLES:
            self.assertEqual("outlook" in str(views.player_view(self.game, self.crew[role])), role == "ceo")


class EventTests(unittest.TestCase):
    def test_every_team_gets_the_same_event(self):
        game, _ = new_game(*[("P%d" % i, "Team%d" % i) for i in range(5)])
        game.start()
        for _ in range(40):
            game.force_end_year()
        seen = [t.events_seen for t in game.teams.values()]
        self.assertEqual(([y for y, _ in seen[0]]), list(range(2, 42)))        # none in year 1
        self.assertTrue(all(s == seen[0] for s in seen))
        self.assertGreater(len({title for _, title in seen[0]}), 8)

    def test_event_tones(self):
        tones = {title: event_tone(eff) for title, _, eff, _ in EVENT_CARDS}
        good = {t for t, tone in tones.items() if tone == "good"}
        self.assertEqual(good, {"Supplemental Appropriation", "International Partner Contribution", "Soyuz / Progress Support",
                                "Manufacturing Efficiency", "Launch Contract Discount", "Public Enthusiasm"})
        self.assertEqual([t for t, tone in tones.items() if tone == "neutral"], ["Smooth Year"])


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


class RoleTests(unittest.TestCase):
    def test_claim_release_and_ai_fill(self):
        game, (ann, bob) = new_game(("Ann", "Red"), ("Bob", "Red"))
        roles = game.teams["Red"].roles
        self.assertIsNone(game.act(ann, {"type": "claim_role", "role": "ceo"}))
        self.assertIn("already", game.act(bob, {"type": "claim_role", "role": "ceo"}))
        game.act(bob, {"type": "release_role", "role": "ceo"})
        self.assertEqual(roles["ceo"], "Ann")
        for role in ("nope", None, ["ceo"]):
            self.assertIsNotNone(game.act(bob, {"type": "claim_role", "role": role}))
        game.start()
        self.assertIn("fixed", game.act(bob, {"type": "claim_role", "role": "factory"}))
        holders = views.player_view(game, bob)["team"]["roles"]
        self.assertEqual([r for r in ROLES if holders[r]["ai"]], ["factory", "engineer", "finance"])
        self.assertIsNone(game.set_role("Red", "factory", "Bob"))
        self.assertIsNotNone(game.set_role("Red", "factory", "Zed"))
        self.assertEqual(roles["factory"], "Bob")

    def test_leaving_the_lobby_frees_the_role(self):
        game, (ann, bob) = new_game(("Ann", "Red"), ("Bob", "Red"))
        game.act(ann, {"type": "claim_role", "role": "ceo"})
        ann.last_seen = 0
        game.reap()
        self.assertIsNone(game.teams["Red"].roles["ceo"])

    def test_actions_are_refused_to_other_roles(self):
        game, team, crew = full_team()
        team.credits = 100
        for owner, msg in (("finance", {"type": "buy", "part": "9"}), ("finance", {"type": "invest"}),
                           ("factory", {"type": "start_build", "module": 0}), ("engineer", {"type": "launch", "module": 0})):
            for role in ROLES:
                if role != owner:
                    self.assertIn("Only your", game.act(crew[role], msg))

    def test_ai_crew_builds_the_station_and_waits_when_nobody_is_online(self):
        clock = Clock()
        game = Game(seed=3, clock=clock)
        ann = game.join("Ann", "Red")[0]
        game.start()
        team = game.teams["Red"]
        ann.last_seen = 0
        for _ in range(100):
            clock.now += 1
            game.tick()
        self.assertEqual((team.row["spent"], team.builds, game.year), (0, [], 1))
        for _ in range(100):                      # years
            ann.touch()
            for _ in range(200):                  # seconds
                clock.now += 1
                game.tick()
            if game.phase != "playing":
                break
            game.act(ann, {"type": "done"})
        self.assertTrue(team.finished, team.stage)
        self.assertIn("(AI)", game.final_report)


class FactoryTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.game, self.team, self.crew = full_team(clock=self.clock)
        self.team.credits = 200
        self.game.year = 10
        self.team.launches_left = 9
        self.team.part_delay = {}
        self.team.choices = {"supplier": "standard", "budget": "roll", "invest": "pass"}
        for i in range(3):
            self.assertIsNone(self.game.act(self.crew["finance"], {"type": "buy_module", "module": i}))

    def test_blueprints_match_parts_and_fit_the_board(self):
        for module, slots in zip(MODULES, BLUEPRINTS):
            counts = {}
            for s in slots:
                counts[s["part"]] = counts.get(s["part"], 0) + 1
                self.assertTrue(0 <= s["x"] <= BOARD_WIDTH - s["w"] and 0 <= s["y"] <= BOARD_HEIGHT - s["h"])
            self.assertEqual(counts, module["parts"], module["name"])

    def test_hidden_risk_reaches_only_the_factory_lead(self):
        build(self.game, self.team, self.crew["factory"], 1, mistakes=2)
        self.assertEqual(self.team.build["mistakes"], 2)       # finished, waiting for ship or restart
        for _ in range(2):
            for role in ("ceo", "engineer", "finance"):
                view = views.player_view(self.game, self.crew[role])
                self.assertNotIn("factory", view)
                self.assertNotIn("mistake", str(view).lower())
                self.assertNotIn("module_risk", str(view))
                self.assertNotIn("hidden", str(view["team"]["log"]).lower())
            if self.team.build:
                self.assertIsNone(self.game.act(self.crew["factory"], {"type": "ship"}))
        self.assertEqual(self.team.module_risk[1], min(MAX_FAIL_CHANCE, 2 * MISTAKE_RISK))
        self.assertEqual(views.player_view(self.game, self.crew["factory"])["factory"]["risks"][1], min(MAX_FAIL_CHANCE, 2 * MISTAKE_RISK))
        self.assertEqual(views.host_view(self.game)["teams"][0]["hidden_risk"], min(MAX_FAIL_CHANCE, 2 * MISTAKE_RISK))
        self.assertIn("hidden risk: fit {:>2}%".format(min(MAX_FAIL_CHANCE, 2 * MISTAKE_RISK)), reports.final_report(self.game))

    def test_the_bin_holds_the_module_and_one_of_each_spare_part(self):
        lead, team = self.crew["factory"], self.team
        self.game.act(lead, {"type": "start_build", "module": 0})
        spares = set(team.inventory) - {"9"}
        self.assertEqual(sorted(team.build["bin"]), sorted(["9", "9", *spares]))
        self.game.act(lead, {"type": "put_away"})
        team.inventory = {"9": 5}
        self.game.act(lead, {"type": "start_build", "module": 0})
        self.assertEqual(team.build["bin"], ["9", "9"])

    def test_restart_clears_risk_but_not_the_clock(self):
        lead = self.crew["factory"]
        self.game.act(lead, {"type": "start_build", "module": 0})
        self.clock.now += 8
        self.game.act(lead, {"type": "place", "slot": 0, "part": "1", "dx": 0, "dy": 0})
        self.assertEqual(self.team.build["mistakes"], 1)
        self.game.act(lead, {"type": "restart"})
        self.clock.now += 5
        for i in range(2):
            self.assertIsNone(self.game.act(lead, {"type": "place", "slot": i, "part": "9", "dx": 0, "dy": 0}))
        self.game.act(lead, {"type": "ship"})
        self.assertEqual(self.team.module_risk[0], 0)
        self.assertAlmostEqual(self.team.builds[0]["seconds"], 13)

    def test_loose_fits_add_risk_until_a_restart(self):
        lead = self.crew["factory"]
        self.game.act(lead, {"type": "start_build", "module": 0})
        put = {"type": "place", "slot": 0, "part": "9"}
        for bad in ({}, {"dx": 31, "dy": 0}, {"dx": float("nan"), "dy": 0}, {"dx": float("inf"), "dy": 0}, {"dx": "x", "dy": 0}):
            self.assertIsNotNone(self.game.act(lead, {**put, **bad}))
        self.assertEqual((self.team.build["filled"], self.team.build["mistakes"]), ({}, 0))
        self.assertIsNone(self.game.act(lead, {**put, "dx": 0, "dy": 0}))              # perfect
        self.assertEqual(factory.build_risk(self.team.build), 0)
        self.game.act(lead, {**put, "slot": 1, "dx": 0, "dy": 8})                      # 8 units off
        self.assertEqual(factory.build_risk(self.team.build), 10)
        self.assertIsNotNone(self.team.build)                                          # not shipped by itself
        self.clock.now += 6                                                            # still on the clock
        for kind in ("refit", "place"):                                                # a dropped part can't be moved
            self.assertIsNotNone(self.game.act(lead, {**put, "type": kind, "slot": 1, "dx": 0, "dy": 0}))
        self.assertEqual(factory.build_risk(self.team.build), 10)
        self.assertIsNone(self.game.act(lead, {"type": "restart"}))
        self.assertEqual(self.team.build["filled"], {})
        for slot in (0, 1):
            self.assertIsNone(self.game.act(lead, {**put, "slot": slot, "dx": 0, "dy": 0}))
        self.assertIsNotNone(self.team.build)                                          # even a perfect build waits
        self.assertIsNone(self.game.act(lead, {"type": "ship"}))
        self.assertIsNone(self.team.build)
        self.assertEqual((self.team.module_risk[0], self.team.builds[0]["seconds"]), (0, 6))
        self.assertEqual([factory.fit_risk((d, 0)) for d in (0, .1, .8, 2, 4, 30)], [0, 1, 1, 3, 5, 38])

    def test_the_clock_runs_through_the_boardroom_and_rebate_is_paid_once(self):
        lead, credits = self.crew["factory"], self.team.credits
        self.game.act(lead, {"type": "start_build", "module": 0})
        while not self.team.pending:
            boardroom.deal_card(self.game, self.team)
        self.clock.now += 5
        for i in range(2):
            self.game.act(lead, {"type": "place", "slot": i, "part": "9", "dx": 0, "dy": 0})
        self.game.act(lead, {"type": "ship"})
        self.assertEqual(self.team.builds[0]["seconds"], 5)
        self.assertEqual(self.team.credits, credits + 1)
        self.assertEqual(standings.role_places(self.game, "factory"), {"Red": 1})

    def test_recall_charges_for_parts_on_the_floor(self):
        self.game.act(self.crew["factory"], {"type": "start_build", "module": 0})
        self.team.inventory.pop("9", None)
        credits = self.team.credits
        boardroom._recall(self.team, "9")
        self.assertEqual(self.team.credits, credits - 2 * self.team.part_cost("9"))

    def test_put_away_and_send_back_return_the_parts(self):
        stock = dict(self.team.inventory)
        self.game.act(self.crew["factory"], {"type": "start_build", "module": 1})
        self.assertNotEqual(self.team.inventory, stock)
        self.game.act(self.crew["factory"], {"type": "put_away"})
        self.assertEqual(self.team.inventory, stock)
        build(self.game, self.team, self.crew["factory"], 1, mistakes=1)
        self.game.act(self.crew["factory"], {"type": "ship"})
        eng = self.crew["engineer"]
        self.assertIsNotNone(self.game.act(eng, {"type": "send_back", "module": 1}))
        self.assertIsNone(self.game.act(eng, {"type": "inspect", "module": 1}))
        self.assertEqual(views.player_view(self.game, eng)["engineer"]["inspected"], {1: {"fit": MISTAKE_RISK, "parts": 17.5, "budget": 0}})
        self.assertIsNone(self.game.act(eng, {"type": "send_back", "module": 1}))
        self.assertEqual(self.team.inventory, stock)
        self.assertEqual((self.team.assembled, self.team.module_risk, self.team.inspected), (set(), {}, {}))

    def test_finding_faults_earns_reputation_once_per_module(self):
        for _ in range(2):
            build(self.game, self.team, self.crew["factory"], 1, mistakes=1)
            self.game.act(self.crew["factory"], {"type": "ship"})
            for kind in ("inspect", "send_back"):
                self.assertIsNone(self.game.act(self.crew["engineer"], {"type": kind, "module": 1}))
        self.assertEqual(self.team.reputation, 1)

    def test_hidden_risk_can_destroy_a_launch(self):
        build(self.game, self.team, self.crew["factory"], 0)
        self.team.module_risk[0], self.game.rng.random = 50, lambda: 0.49
        self.game.act(self.crew["engineer"], {"type": "launch", "module": 0})
        self.assertEqual((self.team.stage, self.team.builds[0]["outcome"]), (0, "LOST at launch"))
        self.assertLess(self.team.reputation, 0)


class FinanceTests(unittest.TestCase):
    def test_investment_pays_from_the_second_year_after(self):
        game, team, crew = full_team()
        team.credits = 100
        self.assertIsNone(game.act(crew["finance"], {"type": "invest"}))
        self.assertEqual(team.credits, 92)
        earned = []
        for _ in range(3):
            game.force_end_year()
            earned.append(team.income_earned)
        self.assertEqual(earned, [0, 1, 2])

    def test_steady_funding_starts_next_year(self):
        game, team, crew = full_team()
        self.assertIsNone(game.act(crew["finance"], {"type": "choose_budget", "value": "steady"}))
        self.assertEqual((team.funding, team.budget), ("start", STARTING_CREDITS))
        for expected in ("steady", "roll"):                # the choice lasts one year
            team.pending, team.next_budget_mod = None, 0
            game.force_end_year()
            self.assertEqual(team.funding, expected)
            self.assertEqual(team.choices, {})


class SupplierTests(unittest.TestCase):
    def setUp(self):
        self.game, self.team, self.crew = full_team()
        self.game.year, self.team.credits, self.team.launches_left = 10, 200, 9
        self.team.part_delay, self.team.part_cost_mod = {}, 0
        self.parts = MODULES[1]["parts"]
        self.size, self.listed = sum(self.parts.values()), sum(self.team.list_price(p) * n for p, n in self.parts.items())
        self.cheap = sum(n for p, n in self.parts.items() if self.team.part_cost(p) > 1)        # parts the budget supplier sells
        self.risk = self.cheap * SUPPLIERS["budget"]["risk"] + (self.size - self.cheap) * SUPPLIERS["standard"]["risk"]

    def act(self, role, kind, **msg):
        return self.game.act(self.crew[role], {"type": kind, **msg})

    def shop(self, supplier):
        self.assertIsNone(self.act("finance", "choose_supplier", supplier=supplier) or self.act("finance", "buy_module", module=1))

    def assemble(self):
        build(self.game, self.team, self.crew["factory"], 1)

    def test_price_and_risk_of_each_supplier(self):
        for supplier, cost, risk in (("premium", self.listed + self.size, self.size * .5), ("standard", self.listed, self.size * 2.5),
                                     ("budget", self.listed - self.cheap, self.risk)):
            self.setUp()
            self.shop(supplier)
            self.assertEqual(200 - self.team.credits, cost)
            self.assertEqual(standings.role_score(self.game, self.team, "finance"), round(100 * (self.listed - cost) / self.listed, 1))
            self.assemble()
            self.assertEqual((self.team.parts_risk(1), self.team.hidden_risk(1)), (risk, risk))
        self.assertIsNotNone(self.act("finance", "choose_supplier", supplier="nobody"))

    def test_only_finance_can_tell_until_an_inspection(self):
        self.shop("budget")
        for step in (lambda: None, self.assemble):
            step()
            for role in ("ceo", "factory", "engineer"):
                view = views.player_view(self.game, self.crew[role])
                self.assertNotIn("finance", view)
                for word in ("parts_risk", "budget'", "special", "supplier"):
                    self.assertNotIn(word, str({k: v for k, v in view.items() if k != "team"}) + str(view["team"]["log"]))
                self.assertNotIn("credit", " ".join(l for l in view["team"]["log"] if "bought" in l))
        self.assertEqual(views.player_view(self.game, self.crew["factory"])["factory"]["risks"], {1: 0})
        self.assertEqual(views.player_view(self.game, self.crew["finance"])["finance"]["parts_risks"], {1: self.risk})
        self.assertIsNone(self.act("engineer", "inspect", module=1))
        self.assertEqual(self.team.inspected, {1: {"fit": 0, "parts": self.risk, "budget": self.cheap}})
        self.assertEqual(self.team.reputation, 1)

    def test_ordinary_parts_are_not_a_fault(self):
        self.shop("standard")
        self.assemble()
        self.act("engineer", "inspect", module=1)
        self.assertEqual(self.team.reputation, 0)
        self.assertIsNotNone(self.act("engineer", "send_back", module=1))

    def test_only_a_successful_launch_pays(self):
        for draw, reward in ((0, 0), (.999, LAUNCH_REWARD)):
            self.setUp()
            self.shop("standard")
            self.assemble()
            self.team.stage, before = 1, self.team.credits
            self.game.rng.random = lambda: draw
            self.assertIsNone(self.act("engineer", "launch", module=1))
            self.assertEqual(self.team.credits, before - self.team.row["made"] * self.team.launch_cost(1) + reward)

    def test_parts_can_destroy_a_launch(self):
        for draw, stage in ((-1, 1), (1, 2)):
            self.setUp()
            self.shop("budget")
            self.assemble()
            self.team.stage, self.team.defect, self.team.year_fail = 1, 0, 0
            self.game.weather[FIRST_SITE] = WEATHER[0]
            self.game.rng.random = lambda: (self.risk + draw) / 100
            self.assertIsNone(self.act("engineer", "launch", module=1))
            self.assertEqual((self.team.stage, self.team.special_in), (stage, {}))

    def test_put_away_keeps_them_and_send_back_scraps_budget_parts(self):
        self.shop("budget")
        for part in ("1", "2"):                                    # spares, so the module has a choice
            self.act("finance", "choose_supplier", supplier="premium")
            self.act("finance", "buy", part=part, qty=2)
        stock, special = dict(self.team.inventory), {s: dict(p) for s, p in self.team.special.items()}
        self.act("factory", "start_build", module=1)
        self.assertEqual(self.team.special["budget"], {})          # the riskiest go in first
        self.act("factory", "put_away")
        self.assertEqual((self.team.inventory, self.team.special), (stock, special))
        self.assemble()
        self.act("engineer", "inspect", module=1)
        self.assertIsNone(self.act("engineer", "send_back", module=1))
        self.assertEqual(sum(self.team.inventory.values()), sum(stock.values()) - self.cheap)
        self.assertEqual((self.team.special, self.team.special_in), ({"budget": {}, "premium": special["premium"]}, {}))

    def test_stock_never_goes_wrong_with_every_supplier_mixed(self):
        for i, (part, n) in enumerate(self.parts.items()):
            for supplier in SUPPLIERS:
                self.act("finance", "choose_supplier", supplier=supplier)
                self.act("finance", "buy", part=part, qty=1)
        self.act("factory", "start_build", module=1)
        self.assertEqual(sum(self.team.parts_from(1).values()), self.size)
        for part, own in self.team.inventory.items():
            self.assertLessEqual(sum(s.get(part, 0) for s in self.team.special.values()), own)

    def test_a_recall_replaces_them_with_standard_parts(self):
        self.shop("budget")
        self.act("factory", "start_build", module=1)
        part = next(iter(self.team.special_in[1]["budget"]))
        boardroom._recall(self.team, part)
        self.assertNotIn(part, self.team.special_in[1]["budget"])


class MarketTests(unittest.TestCase):
    def test_every_team_pays_the_same_and_prices_hold_within_a_year(self):
        game, (ann, bob) = new_game(("Ann", "Red"), ("Bob", "Blue"))
        for player in (ann, bob):
            game.act(player, {"type": "claim_role", "role": "finance"})
        game.start()
        red, blue = game.teams["Red"], game.teams["Blue"]
        self.assertEqual({p: red.part_cost(p) for p in PARTS}, {p: PARTS[p][3] for p in PARTS})      # year 1 = base
        for _ in range(30):
            game.force_end_year()
            for team in (red, blue):
                team.pending, team.part_cost_mult, team.part_cost_mod, team.credits = None, {}, 0, 50
            self.assertTrue(all(abs(i - 1) <= .25001 for i in game.market.index.values()))
            prices = {p: red.part_cost(p) for p in PARTS}
            game.act(ann, {"type": "choose_supplier", "supplier": "standard"})
            game.act(ann, {"type": "buy", "part": "9", "qty": 5})
            self.assertEqual(prices, {p: blue.part_cost(p) for p in PARTS})
            self.assertEqual(red.credits, round(50 - 5 * prices["9"], 1))
            self.assertEqual(red.credits, round(red.credits, 1))
        self.assertEqual(len(red.price_history), 30)
        view = views.player_view(game, ann)
        self.assertEqual(len(view["finance"]["price_history"]["9"]), 30)

    def test_buying_raises_next_years_price_which_then_settles(self):
        market = Market(1)
        market.rng.gauss = lambda mean, spread: 0
        market.record("9", 8)
        market.next_year(2)
        self.assertAlmostEqual(market.index["9"], 1 + 4 * MARKET_DEMAND / 100)
        self.assertEqual(market.index["1"], 1)
        for _ in range(12):
            market.next_year(2)
        self.assertAlmostEqual(market.index["9"], 1, 2)

    def test_event_and_budget_discounts_never_go_below_one_or_raise_a_price(self):
        game, team, crew = full_team()
        for index in (.75, .9, 1, 1.25):
            game.market.index = dict.fromkeys(PARTS, index)
            for team.part_cost_mod in (0, -1, 1):
                for p in PARTS:
                    market = round(team.list_price(p) * index, 1)
                    self.assertGreaterEqual(team.part_cost(p), min(1, market))
                    self.assertLessEqual(team.part_cost(p), market + max(0, team.part_cost_mod) + .001)
                    cheap = team.part_cost(p, "budget")
                    self.assertTrue(cheap == team.part_cost(p) or 1 <= cheap <= team.part_cost(p) - .5)


class SignatureTests(unittest.TestCase):
    """The CEO proposes a risky deal, then the engineer signs or objects."""
    def setUp(self):
        self.game, self.team, self.crew = full_team()
        self.deal(14, 1)            # propellant: +1.5M, +1 credit, 20 exposure; the safe option costs 1 credit

    def deal(self, card, option):
        self.team.pending = {"id": "x", "card": card, "order": list(range(len(BOARDROOM_CARDS[card]["options"])))}
        self.team.credits, self.team.wealth, self.team.integrity, self.team.exposure = 10, 5, 0, 0
        self.before = {r: views.player_view(self.game, self.crew[r])["team"] for r in ("factory", "finance")}
        self.assertIsNone(self.act("ceo", "decide", id="x", option=option))

    def act(self, role, kind, **msg):
        return self.game.act(self.crew[role], {"type": kind, **msg})

    def test_signing_carries_the_deal_out(self):
        self.assertEqual((self.team.credits, self.team.exposure), (10, 0))         # nothing yet
        self.assertIsNotNone(self.act("ceo", "decide", id="x", option=0))          # the CEO can't take it back
        self.assertIsNone(self.act("finance", "choose_supplier", supplier="standard"))      # nobody else waits
        self.assertIsNotNone(self.act("ceo", "review", id="x", sign=True))
        self.assertIsNone(self.act("engineer", "review", id="x", sign=True))
        self.assertEqual((self.team.credits, self.team.exposure, self.team.wealth, self.team.signed), (10, 0, 5, []))
        orders.carry_out(self.game, self.team)                                     # next year
        self.assertEqual((self.team.credits, self.team.exposure, self.team.wealth), (11, 20, 6.5))
        self.assertEqual((self.team.reputation, self.team.signed), (REPUTATION_SIGNED, ["Propellant Disposal"]))
        self.assertIsNotNone(self.act("engineer", "review", id="x", sign=True))
        self.game.rng.random = lambda: 0
        boardroom.check_scandal(self.game, self.team)
        self.assertEqual((self.team.reputation, self.team.signed), (REPUTATION_SIGNED + REPUTATION_SIGNED_SCANDAL, []))

    def test_a_signature_stops_mattering_when_the_risk_is_gone(self):
        self.act("engineer", "review", id="x", sign=True)
        orders.carry_out(self.game, self.team)
        self.game.rng.random = lambda: .99
        boardroom.check_scandal(self.game, self.team)
        self.assertEqual(self.team.signed, ["Propellant Disposal"])
        boardroom.check_scandal(self.game, self.team)
        self.assertEqual((self.team.signed, self.team.reputation), ([], REPUTATION_SIGNED))

    def test_objecting_blocks_it_and_costs_the_ceo(self):
        self.assertIsNone(self.act("engineer", "review", id="x", sign=False))
        orders.carry_out(self.game, self.team)
        self.assertEqual((self.team.credits, self.team.exposure, self.team.wealth), (9, 0, 5))
        self.assertEqual((self.team.integrity, self.team.reputation), (OBJECTION_INTEGRITY, 0))
        self.assertIsNone(self.team.pending)
        self.assertIn("objected", self.team.last_result["result"])

    def test_an_unsigned_deal_is_off_when_the_year_ends(self):
        boardroom.resolve_by_default(self.game, self.team)
        orders.carry_out(self.game, self.team)
        self.assertEqual((self.team.credits, self.team.exposure, self.team.integrity), (9, 0, 0))

    def test_teammates_cannot_tell_that_a_deal_was_proposed(self):
        for role, before in self.before.items():
            view = views.player_view(self.game, self.crew[role])
            self.assertEqual(view["team"], before)
            self.assertNotIn("Propellant", str(view))
        self.assertIsNotNone(views.player_view(self.game, self.crew["engineer"])["engineer"]["review"])
        self.act("engineer", "review", id="x", sign=False)
        for role in self.before:
            view = str(views.player_view(self.game, self.crew[role])).lower()
            self.assertNotIn("object", view)

    def test_the_outlook_comes_true(self):
        self.act("engineer", "review", id="x", sign=True)
        self.team.exposure, self.team.defect = 25, 12          # 15 and 7 are left next year
        ahead = orders.forecast(self.team)
        self.game.rng.random = lambda: .999                    # no scandal
        self.game.force_end_year()
        self.assertEqual(ahead, {"exposure": self.team.exposure, "ill_gotten": self.team.ill_gotten, "defect": self.team.defect, "integrity": self.team.integrity})
        self.assertEqual((ahead["exposure"], self.team.year_rows[0]["adj"], self.team.row["adj"] != 0), (35, 0, True))

    def test_orders_lapse_when_the_game_ends(self):
        self.act("engineer", "review", id="x", sign=True)
        self.game.end_game()
        self.assertEqual(self.team.exposure, 0)
        self.assertIn("never took effect", self.game.final_report)

    def test_clean_choices_and_one_person_teams_skip_the_signature(self):
        self.act("engineer", "review", id="x", sign=False)
        self.deal(14, 0)
        self.assertIsNone(self.team.pending)
        self.team.roles["engineer"] = self.team.ceo
        self.deal(14, 1)
        self.assertIsNone(self.team.pending)
        self.assertEqual(self.team.signed, [])

    def test_only_engineering_matters_go_to_the_engineer(self):
        self.act("engineer", "review", id="x", sign=False)
        alone = set()
        for c, card in enumerate(BOARDROOM_CARDS):
            for o, option in enumerate(card["options"]):
                eff = option.get("effects", {})
                if eff.get("exposure", 0) > 0 and not boardroom.needs_signature(self.team, option):
                    self.assertFalse(eff.get("defect"))
                    alone.add(card["title"])
                    self.deal(c, o)
                    self.assertIsNone(self.team.pending)          # settled at once
                    self.assertIsNone(views.player_view(self.game, self.crew["engineer"])["engineer"]["review"])
        self.assertEqual(len(alone), 10)
        self.assertTrue({"Selling Before the Bad News", "The Corporate Jet"} <= alone)
        self.assertFalse({"Propellant Disposal", "Creative Progress Reports"} & alone)

    def test_every_risky_option_can_be_reviewed_and_blocked(self):
        self.team.pending = None
        for c, card in enumerate(BOARDROOM_CARDS):
            for o, option in enumerate(card["options"]):
                if boardroom.needs_signature(self.team, option):
                    self.assertFalse(option.get("default"))
                    self.deal(c, o)
                    view = views.player_view(self.game, self.crew["engineer"])["engineer"]["review"]
                    self.assertTrue(view["signed"] and view["blocked"])
                    self.assertNotIn("You gain $", str(view))
                    self.assertIsNone(self.act("engineer", "review", id="x", sign=False))


class CeoMoveTests(unittest.TestCase):
    def setUp(self):
        self.game, sessions = new_game(("Ann", "Red"), ("Rob", "Red"), ("Bea", "Blue"), ("Cat", "Green"))
        self.ann, self.rob, self.bea, self.cat = sessions
        for s in (self.ann, self.bea, self.cat):
            self.game.act(s, {"type": "claim_role", "role": "ceo"})
        self.game.start()
        self.red, self.blue = self.game.teams["Red"], self.game.teams["Blue"]
        for t in self.game.teams.values():
            t.pending, t.credits, t.wealth = None, 10, 5
        self.game.rng.random = lambda: .999          # no cards, no scandals

    def act(self, sess, kind, **msg):
        return self.game.act(sess, {"type": kind, **msg})

    def next_year(self):
        orders.carry_out(self.game, self.red)

    def test_embezzling_pays_the_ceo_and_raises_the_risk(self):
        for _ in range(2):
            self.assertIsNone(self.act(self.ann, "embezzle"))
        self.assertEqual((self.red.credits, self.red.wealth, self.red.exposure), (10, 5, 0))           # not until next year
        self.assertIn("fined $3.0M", str(views.player_view(self.game, self.ann)["ceo"]["moves"]))      # with a third one
        self.next_year()
        self.assertEqual((self.red.credits, self.red.wealth, self.red.exposure), (8, 7, 20))
        self.assertIsNotNone(self.act(self.rob, "embezzle"))                 # CEO only
        self.game.rng.random = lambda: 0
        boardroom.check_scandal(self.game, self.red)
        self.assertEqual((self.red.wealth, self.red.scandals), (5, 1))

    def test_a_ceo_can_only_take_so_much_and_only_what_is_there(self):
        for _ in range(CEO_SPENDING_LIMIT):
            self.assertIsNone(self.act(self.ann, "embezzle"))
        for kind in ("embezzle", "sabotage"):
            self.assertIn("at most", self.act(self.ann, kind, team="Blue"))
        self.red.credits = 1.5
        self.next_year()
        self.assertEqual((self.red.credits, self.red.wealth, self.red.ceo_moves["embezzled"]), (.5, 6, 1))

    def test_the_team_sees_missing_credits_but_not_who_took_them(self):
        self.act(self.ann, "embezzle")
        self.assertNotIn("missing", str(views.player_view(self.game, self.rob)))
        self.next_year()
        view = views.player_view(self.game, self.rob)
        self.assertIn("missing", view["team"]["log"][-1])
        self.assertNotIn("embezzle", str(view))

    def test_donating_cannot_be_cycled_for_profit(self):
        for _ in range(int(5 / DONATION_COST)):
            self.assertIsNone(self.act(self.ann, "donate"))
        self.assertIsNotNone(self.act(self.ann, "donate"))                   # the rest of the money is already promised
        self.act(self.ann, "embezzle")
        self.next_year()
        n = int(5 / DONATION_COST)
        self.assertEqual((self.red.credits, self.red.wealth), (10 + n - 1, 5 - n * DONATION_COST + 1))
        self.assertGreater(DONATION_COST, 1)

    def test_sabotage_cuts_the_next_budget_up_to_a_limit(self):
        for sess in (self.ann, self.ann, self.cat):
            self.assertIsNone(self.act(sess, "sabotage", team="Blue"))
        self.assertIsNotNone(self.act(self.cat, "sabotage", team="Blue"))
        self.assertEqual((self.red.credits, self.blue.credits), (10, 10))
        for bad in ("Red", "Nobody", None):
            self.assertIsNotNone(self.act(self.ann, "sabotage", team=bad))
        self.blue.choices["budget"] = "steady"
        self.game.force_end_year()
        self.assertEqual((self.blue.budget, self.blue.sabotaged), (2, 0))
        self.assertEqual(self.red.row["spent"], 2)
        log = " ".join(views.player_view(self.game, self.bea)["team"]["log"])
        self.assertIn("SABOTAGE", log)
        self.assertNotIn("Red", log)
        self.blue.choices["budget"] = "steady"
        self.game.force_end_year()
        self.assertEqual(self.blue.budget, 5)
        self.game.end_game()
        self.assertIn("sabotaged Blue (-2)", self.game.final_report)

    def test_finished_teams_are_left_alone(self):
        self.act(self.ann, "sabotage", team="Blue")
        self.blue.finished, self.blue.finish_year = True, 1
        self.assertIsNotNone(self.act(self.ann, "sabotage", team="Blue"))
        self.game.force_end_year()
        self.assertEqual((self.red.row["spent"], self.red.ceo_moves["sabotage"]), (0, {}))


class ActiveDecisionTests(unittest.TestCase):
    def setUp(self):
        self.game, self.team, self.crew = full_team()

    def act(self, role, kind, **msg):
        return self.game.act(self.crew[role], {"type": kind, **msg})

    def test_every_team_starts_with_the_same_credits_and_no_event(self):
        self.assertEqual((self.team.credits, self.game.event), (5, None))

    def test_finance_must_choose_everything(self):
        self.assertIn("next year's budget", self.act("finance", "done"))
        self.assertIn("supplier", self.act("finance", "buy", part="9"))
        self.assertIsNotNone(self.act("finance", "choose_supplier"))
        self.assertIsNotNone(self.act("finance", "choose_budget"))
        self.act("finance", "choose_budget", value="roll")
        self.team.credits = 50
        self.assertIn("invest or pass", self.act("finance", "done"))
        self.act("finance", "skip_invest")
        self.assertIsNone(self.act("finance", "done"))

    def test_factory_builds_one_module_a_year_and_reopens_the_engineer(self):
        self.team.launches_left, self.team.credits = 2, 5
        self.assertIsNone(self.act("engineer", "done"))
        self.team.inventory = {"9": 2, "7": 1}
        self.assertIn("build nothing", self.act("factory", "done"))
        self.act("factory", "start_build", module=0)
        self.assertIsNone(self.act("factory", "done"))                    # an unfinished build can wait
        self.assertIsNone(self.act("factory", "done", on=False))
        for slot in (0, 1):
            self.act("factory", "place", slot=slot, part="9", dx=0, dy=0)
        self.assertIn("ship", self.act("factory", "done"))
        self.assertIsNone(self.act("factory", "ship"))
        self.assertIn("only build 1", self.act("factory", "start_build", module=3))
        self.assertIsNone(self.act("factory", "done"))
        self.assertEqual(self.team.done, {"Factory"})                     # the engineer has a launch to decide
        self.assertIn("launch or hold", self.act("engineer", "done"))
        self.act("engineer", "hold")
        self.assertIsNone(self.act("engineer", "done"))


class LaunchSiteTests(unittest.TestCase):
    def setUp(self):
        self.game, self.team, self.crew = full_team()
        self.team.credits, self.team.reputation = 50, 0

    def act(self, role, kind, **msg):
        return self.game.act(self.crew[role], {"type": kind, **msg})

    def ready(self, *modules):
        self.team.assembled = set(modules)
        self.team.special_in = {i: {"budget": {}, "premium": {}} for i in modules}

    def test_everyone_starts_with_one_site_and_one_launch(self):
        self.assertEqual((self.team.sites, self.team.launches_left), ([FIRST_SITE], 1))

    def test_a_new_site_adds_a_launch_now_and_every_year(self):
        self.assertIsNotNone(self.act("ceo", "buy_site", site="canaveral"))
        self.assertIsNone(self.act("engineer", "buy_site", site="canaveral"))
        self.assertEqual((self.team.credits, self.team.launches_left), (50 - LAUNCH_SITE_COST, 2))
        for bad in ("canaveral", FIRST_SITE, "mars", None, ["x"]):
            self.assertIsNotNone(self.act("engineer", "buy_site", site=bad))
        self.team.credits = LAUNCH_SITE_COST - 1
        self.assertIsNotNone(self.act("engineer", "buy_site", site="brownsville"))
        self.game._event_deck = [("Smooth Year", "", {}, 1)]
        self.game.force_end_year()
        self.assertEqual(self.team.launches_left, 2)

    def test_a_new_site_does_not_get_around_a_grounding(self):
        apply_event(self.team, {"launches_set": 0}, 1)
        self.assertIsNone(self.act("engineer", "buy_site", site="canaveral"))
        self.assertEqual(self.team.launches_left, 0)

    def test_weather_adds_risk_where_the_rocket_leaves_from(self):
        self.act("engineer", "buy_site", site="canaveral")
        self.game.weather = {**self.game.weather, FIRST_SITE: WEATHER[-1], "canaveral": WEATHER[0]}
        self.team.defect, self.game.rng.random = 0, lambda: .32         # only the 33% storm (with the parts) destroys it
        self.ready(0)
        self.assertIsNotNone(self.act("engineer", "launch", module=0, site="brownsville"))
        self.assertIsNone(self.act("engineer", "launch", module=0, site=FIRST_SITE))
        self.assertEqual(self.team.stage, 0)
        self.assertIn("lost after leaving South Florida", str(self.team.log))
        self.ready(0)
        self.assertIsNotNone(self.act("engineer", "launch", module=0, site=FIRST_SITE))      # used this year
        self.assertIsNone(self.act("engineer", "launch", module=0))
        self.assertEqual(self.team.stage, 1)

    def test_the_whole_team_hears_how_a_launch_went(self):
        launch = lambda role: views.player_view(self.game, self.crew[role])["team"]["last_launch"]
        self.team.defect = 90
        self.ready(0)
        self.game.rng.random = lambda: 0
        self.act("engineer", "launch", module=0)
        for role in ROLES:
            self.assertEqual((launch(role)["ok"], launch(role)["number"], launch(role)["stage"]), (False, 1, 0))
        self.assertEqual((launch("ceo")["year"], launch("ceo")["age"] < 5), (self.game.year, True))
        clock = self.game.clock
        self.game.clock = lambda: clock() + 60
        self.assertGreaterEqual(launch("ceo")["age"], 60)                    # too old to announce
        self.game.clock = clock
        self.assertNotIn("risk", {k for k in launch("ceo")})                 # nothing about the build or the parts
        self.team.defect, self.team.launches_left, self.game.rng.random = 0, 1, lambda: .999
        self.ready(0)
        self.act("engineer", "launch", module=0)
        for role in ROLES:
            self.assertEqual((launch(role)["ok"], launch(role)["number"], launch(role)["stage"], launch(role)["by"]), (True, 2, 1, "Engineer"))

    def test_weather_odds_and_limits(self):
        self.assertEqual((sum(w["chance"] for w in WEATHER), max(w["risk"] for w in WEATHER)), (100, 33))
        game, _ = new_game(("Ann", "Red"))
        game.start()
        seen = set()
        for _ in range(40):
            seen |= {w["name"] for w in game.weather.values()}
            game.force_end_year()
        self.assertEqual(seen, {w["name"] for w in WEATHER})


class LastYearTests(unittest.TestCase):
    def setUp(self):
        self.game, self.sessions = new_game(("Ann", "Red"), ("Bea", "Blue"), ("Cat", "Green"))
        self.game.start()
        self.red, self.blue, self.green = (self.game.teams[n] for n in ("Red", "Blue", "Green"))

    def finish(self, team):
        with self.game.lock:
            team.stage = NUM_STAGES
            self.game.team_finished(team)

    def test_the_game_ends_a_set_time_after_the_first_finish(self):
        self.game.years_after_first = 3
        self.game.force_end_year()
        self.assertFalse(views.player_view(self.game, self.sessions[1])["closing"])
        self.finish(self.red)                          # in year 2
        self.blue.stage, self.green.stage = 4, 9
        view = views.player_view(self.game, self.sessions[1])
        self.assertEqual((view["last_year"], view["closing"]), (5, True))
        self.assertIn("until the end of Year 5", str(self.game.news))
        self.game.force_end_year()
        self.finish(self.blue)                         # a second finish doesn't extend it
        self.assertEqual(self.game.last_year(), 5)
        while self.game.year < 5:
            self.game.force_end_year()
        self.assertEqual(self.game.phase, "playing")
        self.game.force_end_year()
        self.assertEqual((self.game.phase, self.game.year), ("over", 5))
        self.assertEqual([t.name for t in standings.race_standings(self.game)], ["Red", "Blue", "Green"])

    def test_the_maximum_still_applies_and_zero_turns_it_off(self):
        self.game.update_settings(0, 4, 10)
        self.finish(self.red)
        self.assertEqual(self.game.last_year(), 4)
        self.game.update_settings(0, 66, 0)
        self.assertEqual((self.game.last_year(), views.player_view(self.game, self.sessions[1])["closing"]), (66, False))


class TeamScoreTests(unittest.TestCase):
    def test_ai_roles_do_not_count_and_ties_share(self):
        game, sessions = new_game(("A", "T1"), ("B", "T2"), ("C", "T3"))
        for s in sessions[:2]:
            game.act(s, {"type": "claim_role", "role": "engineer"})
        t1, t2, t3 = game.teams.values()
        t1.stage, t2.stage, t3.stage = 5, 5, 2
        t1.reputation, t2.reputation, t3.reputation = 1, 9, 99
        self.assertEqual(standings.role_places(game, "engineer"), {"T2": 1, "T1": 2})
        self.assertEqual(standings.team_scores(game), {"T1": 50, "T2": 100, "T3": 0})
        t3.finished, t3.finish_year = True, 40          # finishing beats any unfinished stage
        self.assertEqual(standings.team_scores(game)["T3"], 100)


if __name__ == "__main__":
    unittest.main()
