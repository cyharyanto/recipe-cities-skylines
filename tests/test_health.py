"""The city's alarms: they come before a blackout, once, and end only when there is room again."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import city
import health
from health import troubles

ROOM = "x money=9000\nelectricity used/capacity=50/100 water=10/100 sewage=10/100"


class HealthTest(unittest.TestCase):
    def test_a_healthy_city_is_quiet(self):
        self.assertEqual(troubles(ROOM, ["None"], {}), {})

    def test_power_alarm_comes_before_the_limit_and_does_not_flap(self):
        self.assertIn("electricity", troubles(ROOM.replace("50/100", "86/100"), [], {}))
        at80 = ROOM.replace("50/100", "80/100")
        self.assertNotIn("electricity", troubles(at80, [], {}))
        self.assertIn("electricity", troubles(at80, [], {"electricity": ""}))

    def test_one_passing_warning_is_ignored_but_a_fire_is_not(self):
        self.assertEqual(troubles(ROOM, ["NoWorkers"], {}), {})
        self.assertIn("warning Fire", troubles(ROOM, ["Fire"], {}))
        self.assertIn("warning Electricity", troubles(ROOM, ["Electricity"] * 3, {}))

    def test_every_service_that_grows_with_the_city_is_watched(self):
        stats = "name used capacity\njails 90 100\nlandfill 99 100\nheating 5 0\nwater 99 100"
        self.assertEqual(list(troubles(ROOM, [], {}, stats)), ["jails"])   # water comes from the status; landfill only fills up

    def test_a_start_up_outlet_and_debt_are_told_apart(self):
        self.assertEqual(troubles(ROOM.replace("sewage=10/100", "sewage=10/0"), [], {}), {})
        self.assertIn("money", troubles(ROOM.replace("9000", "-200"), [], {}))

    def test_one_facility_of_the_city_in_trouble_is_enough(self):
        rows = ["building 7 | Landfill Site | 5,5 | LandfillFull", "building 8 | House | 9,9 | Water", "building 9 | School | 1,1 | Fire", "node 3 | Power Line | 0,0 | ElectricityNotConnected"]
        kinds = {"7": "Garbage/None", "8": "Residential/ResidentialLow", "9": "Education/None"}
        with mock.patch.object(city, "send", lambda lines, root=None: [("ok", "id | kind\n" + f"{i} | {k}") for i, k in kinds.items()]):
            found = city.facilities(rows, {})
        self.assertEqual(list(found), [("7", "LandfillFull")])
        self.assertIn("Landfill Site", troubles(ROOM, ["LandfillFull"], {}, facilities=found)["facility 7 LandfillFull"])
        with mock.patch.object(city, "send", lambda lines, root=None: [("refused", "unknown command"), ("skipped", ""), ("skipped", "")]):
            self.assertEqual(city.facilities(rows, {}), {})   # an older mod

    def test_what_the_player_wants_so_does_not_wake(self):
        with tempfile.TemporaryDirectory() as d:
            health.choose(Path(d), ["ignore=Pollution"])
            wake = health.chosen(Path(d))
        self.assertEqual(troubles(ROOM, ["Pollution"] * 9, {}, wake=wake, facilities={("7", "Pollution"): "Clinic reports Pollution"}), {})
        self.assertIn("warning Water", troubles(ROOM, ["Pollution, Water"] * 3, {}, wake=wake))

    def test_one_full_street_wakes_and_names_the_place(self):
        row = ("5", "Gate Road", "1,1", "2,2", "93", "60")
        self.assertIn("1,1 to 2,2", troubles(ROOM, [], {}, streets=[row])["street 5"])
        self.assertEqual(troubles(ROOM, [], {}, streets=[(*row[:4], "85", "60")]), {})
        self.assertIn("street 5", troubles(ROOM, [], {"street 5": ""}, streets=[(*row[:4], "85", "60")]))

    def test_a_high_demand_bar_wakes_and_does_not_flap(self):
        bars = "\ndemand residential=24 commercial=50 workplace={}"
        self.assertEqual(list(troubles(ROOM + bars.format(72), [], {})), ["demand workplace"])
        self.assertEqual(troubles(ROOM + bars.format(66), [], {}), {})
        self.assertIn("demand workplace", troubles(ROOM + bars.format(66), [], {"demand workplace": ""}))

    def test_the_assistant_chooses_what_wakes_it_and_a_slip_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            self.assertEqual(health.chosen(folder), health.WAKE)
            health.choose(folder, ["full=95", "cash=50000"])
            wake = health.chosen(folder)
            self.assertEqual((wake["full"], wake["cash"], wake["many"]), (95, 50000, health.WAKE["many"]))
            health.choose(folder, ["fires=3"])
            wake = health.chosen(folder)
            self.assertEqual([len(troubles(ROOM.replace("9000", "90000"), ["Fire"] * n, {}, wake=wake)) for n in (1, 2, 3)], [0, 0, 1])
            health.choose(folder, ["without=garbage-processing"])
            full = "name used capacity\ngarbage-processing 62352 24000\njails 99 100"
            self.assertEqual(list(troubles(ROOM.replace("9000", "90000"), [], {}, full, health.chosen(folder))), ["jails"])
            health.choose(folder, ["without="])
            for slip in ("ful=9", "cash=", "--help", "without=garbage"):
                self.assertRaises(ValueError, health.choose, folder, ["many=9", slip])
            self.assertEqual(health.chosen(folder), wake)
        self.assertEqual(list(troubles(ROOM.replace("50/100", "90/100"), [], {}, wake=wake)), ["money"])


if __name__ == "__main__":
    unittest.main()
