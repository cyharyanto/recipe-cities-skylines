"""The whole jobs, against a stand-in for the game that records what it was asked."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import city
import town

LANE = [(0, 0), (100, 0), (100, 100), (200, 100)]


STREET = "id | name | a | b\n3 | Any Road | 464,334 | 528,447"


class TownTest(unittest.TestCase):
    def play(self, answer):
        """Every batch sent, as lists of commands. A refusal skips the rest of its batch, as in the game."""
        batches = []

        def send(lines, root=None, timeout=0):
            batches.append(lines)
            out = []
            for line in lines:
                out.append(answer(line) if all(o == "ok" for o, _ in out) else ("skipped", ""))
            return out

        patch = mock.patch.object(city, "send", send)
        patch.start()
        self.addCleanup(patch.stop)
        return batches

    def test_lane_pieces_join_and_keep_their_ends(self):
        p = town.pieces(LANE)
        self.assertEqual((p[0][0], p[-1][2]), (LANE[0], LANE[-1]))
        self.assertTrue(all(a[2] == b[0] for a, b in zip(p, p[1:])))

    def test_street_pipes_all_of_the_road_and_zones_in_later_batches(self):
        sent = self.play(lambda line: ("ok", "id | name" if line.startswith("map-") else "changed=3 usable=4"))
        town.street("Gravel Road", LANE, "ResidentialLow", "none")
        sent[:] = [batch for batch in sent if not batch[0].startswith("map-")]
        kinds = [batch[0].split()[0] + " " + batch[0].split('"')[1] if '"' in batch[0] else batch[0].split()[0] for batch in sent]
        self.assertEqual(kinds[:3], ["test-road Gravel Road", "road Gravel Road", "road Water Pipe"])
        self.assertEqual(set(kinds[3:]), {"zone"})
        self.assertEqual([l.replace("Gravel Road", "Water Pipe") for l in sent[1]], sent[2])

    def zoned(self, goes_on, homes=""):
        """What a street 200 m long clears after zoning, and what it says."""
        def answer(line):
            if line.startswith("map-buildings"):
                return "ok", "id | name | x,z | problems" + (homes if float(line.split()[1]) > 100 else "")
            return "ok", "id | name | a | b" if line.startswith("map-roads") else "changed=3 usable=4"
        sent = self.play(answer)
        said = town.street("Gravel Road", [(0, 0), (200, 0)], "ResidentialLow", goes_on)
        return [tuple(map(float, b[0].split()[2:])) for b in sent if b[0].startswith("zone Unzoned")], said

    def test_a_street_stays_open_at_the_ends_it_was_said_to_go_on_from_and_only_there(self):
        for goes_on, west, east in (("start", True, False), ("end", False, True), ("both", True, True), ("none", False, False)):
            squares, _ = self.zoned(goes_on)
            self.assertEqual((any(x2 <= 0 for _, _, x2, _ in squares), any(x1 >= 200 for x1, *_ in squares)), (west, east), goes_on)
            self.assertTrue(all(x2 <= 0 or x1 >= 200 for x1, _, x2, _ in squares), "nothing beside the street itself is cleared")

    def test_nothing_is_built_until_someone_said_whether_the_street_goes_on(self):
        for unsaid in (None, "", "perhaps"):
            sent = self.play(lambda line: ("ok", ""))
            with self.assertRaisesRegex(town.Stopped, "goes on"):
                town.street("Gravel Road", LANE, "ResidentialLow", unsaid)
            self.assertEqual(sent, [])

    def test_what_stands_beyond_an_end_keeps_its_ground_and_is_named(self):
        squares, said = self.zoned("both", "\n8 | Haus Sonne | 220,0 | None")
        self.assertTrue(squares and all(x2 <= 0 for _, _, x2, _ in squares))
        self.assertIn("NOT kept free, because this stands there: Haus Sonne", said)

    def test_the_ground_ahead_of_a_diagonal_lane_is_freed_along_the_lane(self):
        import math
        sent = self.play(lambda line: ("ok", {"map-roads": STREET, "map-buildings": "id | name | x,z | problems"}.get(line.split()[0], "")))
        town.keep((464, 334), (528, 447))
        squares = [tuple(map(float, b[0].split()[2:])) for b in sent if b[0].startswith("zone")]
        for ahead in range(4, 45, 2):   # every spot that the longer street would cover
            k = ahead / math.dist((464, 334), (528, 447))
            x, z = 528 + 64 * k, 447 + 113 * k
            self.assertTrue(any(a <= x <= c and b <= z <= d for a, b, c, d in squares), ahead)

    def test_a_point_where_no_street_ends_is_refused_instead_of_freeing_the_wrong_ground(self):
        sent = self.play(lambda line: ("ok", STREET if line.startswith("map-roads") else "id | name | x,z | problems"))
        with self.assertRaisesRegex(town.Stopped, "where the street ends now"):
            town.keep((528, 447), (592, 560))   # where it is to go, not where it ends
        self.assertFalse([line for batch in sent for line in batch if line.startswith("zone")])

    def test_ground_with_a_building_on_it_is_left_alone(self):
        sent = self.play(lambda line: ("ok", STREET if line.startswith("map-roads") else "id | name | x,z | problems\n8 | Haus Sonne | 540,470 | None"))
        with self.assertRaisesRegex(town.Stopped, "Haus Sonne"):
            town.keep((464, 334), (528, 447))
        self.assertTrue(all(line.startswith("map-") for batch in sent for line in batch))

    def test_a_street_says_when_its_pipe_is_not_joined_whatever_the_pipe_is_called(self):
        for pipe, dry in (("", True), ("\n5 | Rohr XL | 0,0 | 0,-90", False), ("\n5 | Basic Road | 0,0 | 0,-90", True)):
            self.play(lambda line: ("ok", "id | name" + pipe) if line.startswith("map-roads") else ("ok", ""))
            self.assertEqual("touches no other Rohr XL" in town.street("Basic Road", [(0, 0), (90, 0)], pipe="Rohr XL"), dry, pipe)

    def test_street_builds_nothing_when_any_part_is_refused(self):
        sent = self.play(lambda line: ("refused", "SlopeTooSteep") if "bend=100,100" in line else ("ok", ""))
        with self.assertRaises(town.Stopped):
            town.street("Basic Road", LANE)
        self.assertTrue(all(line.startswith(("test-", "map-")) for batch in sent for line in batch), sent)

    def test_first_builds_once_at_the_first_accepted_spot(self):
        sent = self.play(lambda line: ("ok", "cost=1") if " 5 6" in line or " 7 8" in line else ("refused", "ObjectCollision"))
        town.first('place "Regular Park"', [(1, 2), (5, 6), (7, 8)])
        self.assertEqual([b[0] for b in sent if not b[0].startswith("test-")], ['place "Regular Park" 5 6'])

    def test_every_spot_is_tested_once_whether_or_not_the_mod_stops_at_a_refusal(self):
        for stops in (True, False):
            asked, messages = [], []
            def send(lines, *_, **__):
                messages.append(lines)
                out = []
                for line in lines:
                    if stops and out and out[-1][0] != "ok":
                        out.append(("skipped", ""))
                        continue
                    asked.append(line)
                    out.append(("ok", "cost=1") if line.endswith(" 9") or line.endswith(" 5") else ("refused", "no"))
                return out
            with mock.patch.object(city, "send", send):
                got = [(n, outcome) for n, outcome, _ in town.tried([f"test-x {i}" for i in range(20)])]
            self.assertEqual([n for n, outcome in got if outcome == "ok"], [5, 9])
            self.assertEqual(asked, [f"test-x {i}" for i in range(20)])
        self.assertEqual(len(messages), 2)   # the newer mod answers sixteen at a time

    def test_sites_are_the_strongest_that_fit_and_nothing_is_built(self):
        wind = "columns x from 0 every 100\nz=100: 10 90 0\nz=0: 50 80 70"
        sent = self.play(lambda line: ("ok", wind) if line.startswith("resources") else
                         ("refused", "ObjectCollision") if " 100 100" in line else ("ok", "cost=6000"))
        found = town.best_sites("Wind Turbine", "Wind", (0, 0, 200, 100), count=2)
        self.assertEqual([row.split()[0] for row in found.splitlines()], ["100,0", "200,0"])
        self.assertTrue(all(b[0].startswith(("resources", "test-")) for b in sent))

    @staticmethod
    def land(standing=""):
        """A game in which no pole may stand at 200,0, with the given network already there."""
        def answer(line):
            if line.startswith("map-roads"):
                return "ok", "id | name | x1,z1 | x2,z2" + standing
            blocked = line.split('" ')[1].split()[2:] == ["200", "0"]
            return ("refused", "ObjectCollision") if blocked else ("ok", "cost=10")
        return answer

    def built(self, batches):
        return [b[0].split('" ')[1].split() for b in batches if b[0].startswith("road")]

    def test_wire_moves_a_pole_but_never_splits_the_line(self):
        sent = self.play(self.land())
        said = town.wire([(0, 0), (200, 0), (400, 0)])
        first, second = self.built(sent)
        self.assertEqual(first[2:], second[:2])
        self.assertNotEqual(first[2:], ["200", "0"])
        self.assertIn("cost 20", said)

    def test_wire_starts_at_the_pole_that_stands_there_and_not_beside_it(self):
        sent = self.play(self.land("\n7 | Power Line | -90,0 | 5,-9\n8 | Water Pipe | 0,0 | 0,50"))
        town.wire([(0, 0), (150, 0)])
        self.assertEqual(self.built(sent)[0][:2], ["5", "-9"])

    def test_first_passes_over_a_spot_that_would_cost_a_home(self):
        sent = self.play(lambda line: ("refused", "this would replace 1 building(s): a house") if " 0 0" in line else ("ok", "cost=5"))
        town.first('place "School"', [(0, 0), (80, 0)])
        self.assertEqual([b for b in sent if b[0].startswith("place")], [['place "School" 80 0']])

    def test_price_adds_up_without_building_and_lists_every_refusal(self):
        sent = self.play(lambda line: ("refused", "OutOfArea") if "9000" in line else ("ok", STATUS.format(paused="True", used=1)) if line == "status"
                         else ("ok", "cost=120 upkeep=0.5 from=0,0"))
        said = town.price(['road "Basic Road" 0 0 50 0', "zone ResidentialLow 0 0 9 9", 'place "Water Tower" 5 5'])
        self.assertIn("2 pieces, cost 240, upkeep 1 a week", said)
        self.assertIn("bank: 49972 -> 49732", said)
        self.assertIn("nothing", town.price(["zone ResidentialLow 0 0 9 9"]))
        with self.assertRaisesRegex(town.Stopped, "(?s)2 of 3 .*cost 120.*9000 1.*9000 2"):
            town.price(["place A 9000 1", "place B 1 1", "place C 9000 2"])
        self.assertTrue(all(batch[0].startswith("test-") or batch == ["status"] for batch in sent))

    def test_a_price_says_what_it_does_to_the_weeks_after_it(self):
        for money, income, weekly, expected in ((20000, 1000, 100, "a week: 1000 -> 900\nthe bank is back at 20000 in about 6 weeks"),
                                                (20000, 1000, None, "upkeep is not known"),
                                                (20000, 50, 150, "empty in about 150 weeks"),
                                                (20000, 100, 100, "would not recover"),
                                                (2000, 1000, 100, "3000 is missing; saved in about 3 weeks"),
                                                (2000, -10, 0, "3000 is missing, if nothing")):
            with self.subTest(expected):
                self.assertIn(expected, town.afterwards({"money": money, "weekly-balance": income}, 5000, weekly))


class LandTest(unittest.TestCase):
    """Heights are rounded to whole metres, as the game's survey gives them."""

    def land(self, height):
        return {(x, z): round(height(x, z)) for x in range(-400, 401, 20) for z in range(-400, 401, 20)}

    def test_a_lane_stays_level_on_a_round_hill(self):
        import math
        hill = lambda x, z: 200 - math.hypot(x, z) / 5
        lane = town.level_lane(self.land(hill), (200, 0), 400)
        self.assertGreater(math.dist(lane[0], lane[-1]), 250)
        self.assertLess(max(abs(hill(*p) - 160) for p in lane), 2)

    def test_tiles_for_sale_are_ranked_by_how_easily_they_are_built_on(self):
        flat = "columns x from 0 every 160\n" + "\n".join(f"z={z}: 60x 60x 61x 60x" for z in (480, 320, 160, 0))
        steep = "columns x from 0 every 160\n" + "\n".join(f"z={z}: 60x 90x 120x 150~x" for z in (480, 320, 160, 0))
        tiles = "x z state minx minz maxx maxz price\n1 2 buyable 0 0 480 480 3900\n2 1 buyable 900 0 1380 480 3500\n2 2 owned 0 0 0 0 -"

        def send(lines, root=None, timeout=0):
            return [("ok", tiles if line == "tiles" else steep if line.startswith("survey 900") else flat) for line in lines]

        with mock.patch.object(city, "send", send):
            first, second = town.land().splitlines()
        self.assertIn("tile 1 2", first)
        self.assertIn("3900, 100% slopes less than 4%, 0% water", first)
        self.assertIn("0% slopes less than 4%, 25% water", second)

    def test_flat_land_gives_no_direction(self):
        with self.assertRaisesRegex(town.Stopped, "flat"):
            town.level_lane(self.land(lambda x, z: 60), (0, 0), 400)

    def test_a_lane_ends_at_the_edge_of_what_is_known(self):
        lane = town.level_lane(self.land(lambda x, z: z / 10), (0, 0), 4000)
        self.assertTrue(all(abs(x) <= 480 for x, _ in lane))
        self.assertGreater(len(lane), 15)


def day(n, people=100, happiness=70, paused="False"):
    import datetime
    return {"date": datetime.date(2027, 1, 1) + datetime.timedelta(days=n), "population": people, "happiness": happiness, "paused": paused}


STATUS = """city=X 2 date=2027-05-06 paused={paused} speed=3 building=Allowed money=49972 weekly-balance=-16
population=440 happiness=70 unemployment%=10 crime=0
demand residential=28 commercial=8 workplace=68
electricity used/capacity={used}/15760 water=1/100 sewage=1/100 garbage=0/0 landfill=0/0"""


class SettleTest(unittest.TestCase):
    def test_a_status_is_read_with_its_signs_and_reason_for_standing_still(self):
        r = town.reading(STATUS.format(paused="by-a-game-window", used=1))
        self.assertEqual((r["weekly-balance"], r["money"], r["unemployment%"], r["workplace"], r["paused"]), (-16, 49972, 10, 68, "by-a-game-window"))

    def test_little_moves_when_people_stopped_streaming_in_or_out_and_are_no_less_happy(self):
        self.assertTrue(town.little_moves([day(0), day(21, 102)]))
        self.assertFalse(town.little_moves([day(0), day(20, 100)]), "too short to know")
        self.assertFalse(town.little_moves([day(0), day(21, 120)]), "still filling")
        self.assertFalse(town.little_moves([day(0), day(21, 80)]), "people leave")
        self.assertFalse(town.little_moves([day(0), day(21, 100, 60)]), "happiness fell")
        self.assertTrue(town.little_moves([day(0, 100), day(20, 200), day(41, 202)]), "only the last weeks count")

    def test_trouble_is_named_before_anything_else(self):
        seen = [day(0), day(60, 500, paused="by-a-game-window")]
        self.assertIn("trouble: blackout", town.why_stop(seen, ["blackout"], 8, 440))
        self.assertIn("window", town.why_stop(seen, [], 8, 440))
        self.assertIn("500 people", town.why_stop([day(0), day(5, 500)], [], 8, 440))
        self.assertIsNone(town.why_stop([day(0), day(5)], [], 8, 440))

    def play(self, statuses):
        sent, left = [], list(statuses)

        def send(lines, root=None, timeout=0):
            sent.extend(lines)
            if lines[0] == "status" and not left:
                raise city.Unreachable("the city was closed")
            return [("ok", left.pop(0)) if line == "status" else ("ok", "") for line in lines]

        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.nest = Path(room.name)
        for patch in (mock.patch.object(city, "send", send), mock.patch.object(city, "warnings", lambda: []), mock.patch.object(town.time, "sleep"),
                      mock.patch.object(city, "bridge_root", lambda: self.nest), mock.patch.dict("os.environ", CITY_EAR=str(self.nest))):
            patch.start()
            self.addCleanup(patch.stop)
        return sent

    def test_settle_stops_the_clock_at_new_trouble_but_not_at_the_old(self):
        calm, tight = STATUS.format(paused="False", used=100), STATUS.format(paused="False", used=15000)
        sent = self.play([calm, calm, tight])
        self.assertIn("trouble: electricity", town.settle())
        self.assertEqual([line for line in sent if line.startswith("time")][-1], "time 0")
        self.play([tight, tight, STATUS.format(paused="by-a-game-window", used=15000)])
        said = town.settle()
        self.assertIn("window", said)
        self.assertIn("known before: electricity", said)

    def test_one_fire_does_not_stop_the_city_but_a_spreading_one_does(self):
        calm, window = STATUS.format(paused="False", used=100), STATUS.format(paused="by-a-game-window", used=100)
        for fires, reason in ((1, "window"), (3, "trouble: 3 building")):
            self.play([calm, window])
            seen = iter([[], ["building 1 | House | 0,0 | Fire"] * fires])
            with mock.patch.object(city, "warnings", lambda: next(seen)):
                self.assertIn(reason, town.settle())

    def test_a_warning_that_is_understood_does_not_stop_the_city_again(self):
        calm, window = STATUS.format(paused="False", used=100), STATUS.format(paused="by-a-game-window", used=100)
        rows = [f"building {i} | Shop | 0,0 | NoEducatedWorkers" for i in range(3)]
        for knowing, reason in (((), "trouble: 3 building"), (("NoEducatedWorkers",), "window")):
            self.play([calm, window])
            seen = iter([[], rows])
            with mock.patch.object(city, "warnings", lambda: next(seen)):
                self.assertIn(reason, town.settle(knowing=knowing))

    def test_a_city_that_saves_up_runs_on_until_the_money_is_there(self):
        def rich(n, money):
            return dict(day(n), money=money)
        self.assertIsNone(town.why_stop([rich(0, 100), rich(28, 200)], [], 8, 0, 300), "standing still is not enough")
        self.assertIn("300 in the bank", town.why_stop([rich(0, 100), rich(28, 300)], [], 8, 0, 300))
        self.assertIn("trouble", town.why_stop([rich(0, 100), rich(28, 300)], ["blackout"], 8, 0, 300))

    def test_time_never_runs_on_words_that_settle_does_not_know(self):
        self.assertEqual(town.wishes(["6", "people=900", "bank=30000", "knowing=A,B"]), {"weeks": 6, "people": 900, "bank": 30000, "knowing": ["A", "B"]})
        for word in ("--help", "poeple=900", "bank=", "bank=lots", "knowing="):
            sent = self.play([STATUS.format(paused="False", used=100)])
            with self.subTest(word), mock.patch("sys.stdout"), mock.patch("sys.stderr"):
                self.assertEqual(city.main(["settle", word]), 1)
                self.assertFalse([line for line in sent if line.startswith("time")])

    def test_the_players_button_ends_it_before_anything_else(self):
        calm = STATUS.format(paused="False", used=100)
        self.play([calm, STATUS.format(paused="False", used=15000).replace("Allowed", "Locked")])
        self.assertIn("pressed the button", town.settle())

    def test_a_clock_that_may_no_longer_be_paused_is_reported(self):
        calm = STATUS.format(paused="False", used=100)
        self.play([calm, calm.replace("Allowed", "Locked")])
        send = city.send
        with mock.patch.object(city, "send", lambda lines, *a, **k: [("refused", "locked")] if lines == ["time 0"] else send(lines)):
            self.assertIn("may still run: ask the player to pause", town.settle())

    def test_a_pause_that_was_not_ours_is_respected(self):
        self.play([STATUS.format(paused="True", used=100), STATUS.format(paused="False", used=100), STATUS.format(paused="True", used=100)])
        self.assertIn("someone paused", town.settle())

    def test_settle_never_leaves_the_clock_running_after_an_error(self):
        sent = self.play([STATUS.format(paused="False", used=100)])
        with self.assertRaises(city.Unreachable):
            town.settle()
        self.assertEqual(sent[-1], "time 0")


if __name__ == "__main__":
    unittest.main()
