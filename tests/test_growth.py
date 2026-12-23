"""What the saves of one made-up city must tell about how it was built."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import growth

HOME = "L1 2x2 Detached01"


def save(people, frame, built, buildings, segments, water=(50, 100), history=None, **more):
    return {"map": "Bay", "date": "2030-01-01", "frame": frame, "buildIndex": built, "people": people, "happiness": 80, "unemployment": 5,
            "traffic": 90, "tiles": 1, "cash": 1, "loans": 0, "lines": {}, "limits": {n: list(water) for n in growth.CAPACITY},
            "zones": {"ResidentialLow": [90, 100], "Industrial": [0, 0]}, "buildings": buildings, "segments": segments, "history": history or {}, **more}


PIPE = ["Water Pipe", 5, 0, 0, 300, 0, 0]
OLD = [["Water Tower", 3, 0, 50, 0], [HOME, 10, 0, 20, 0], [HOME, 11, 40, 20, 0], ["Regular Park", 12, 80, 20, 0], ["Boulder 01", 1, 9, 9, 1]]
FAR_PIPE = ["Water Pipe", 21, 2000, 0, 2300, 0, 0]


class Growth(unittest.TestCase):
    def test_a_name_on_another_map_is_another_city_and_doubles_count_once(self):
        a, b, twin, other = save(10, 1, 9, [], []), save(20, 5, 9, [], []), save(20, 5, 9, [], []), save(30, 9, 9, [], [], map="Hills")
        self.assertEqual([s["people"] for s in growth.in_order([b, other, twin, a])], [10, 20])
        self.assertEqual(growth.in_order([save(0, 1, 9, [], [])]), [])

    def test_water_counts_only_if_it_was_there_first(self):
        a = save(10, 1, 20, OLD, [PIPE])
        early, late, dry = [HOME, 22, 2010, 20, 0], [HOME, 20.5, 2100, 20, 0], [HOME, 30, 5000, 0, 0]
        b = save(20, 5, 40, OLD + [early, late, dry, [HOME, 31, 60, 20, 0]], [PIPE, FAR_PIPE])
        self.assertEqual(growth.pipes_first([a, b]), (3, 1))   # the one next to old homes is not on fresh land

    def test_a_heating_pipe_brings_water_too(self):
        a, b = save(10, 1, 20, OLD, [PIPE]), save(20, 5, 40, OLD + [[HOME, 22, 2010, 20, 0]], [PIPE, ["Heating Pipe", *FAR_PIPE[1:]]])
        self.assertEqual(growth.pipes_first([a, b]), (1, 1))

    def test_what_is_gone_is_noticed(self):
        self.assertEqual(growth.taken_down(save(10, 1, 20, OLD, []), save(10, 5, 30, OLD[:2], [])), 1)

    def test_services_come_in_the_order_they_were_built(self):
        self.assertEqual(growth.first_services(save(10, 1, 20, OLD, [])), [("water", 0), ("park", 2)])

    def test_a_step_in_capacity_tells_how_full_it_was(self):
        flat = [0, 1000, [100] * 10]
        history = {"EducatedCount": flat, "WaterCapacity": [0, 1000, [50] * 5 + [100] * 5]}
        a, b = save(100, 0, 1, [], [], water=(45, 50)), save(100, 1000, 2, [], [], water=(45, 100), history=history)
        (before, after), = growth.capacity_steps([a, b])["water"]
        self.assertAlmostEqual(before, 0.9)
        self.assertAlmostEqual(after, 0.45)
        history["WaterCapacity"][2] = [100, 96, 100, 104, 100, 97, 100, 103, 99, 100]
        self.assertFalse(growth.capacity_steps([a, b])["water"])   # weather, not a new pump

    def test_names_are_sorted_as_the_game_means_them(self):
        for name, kind in ((HOME, "grown"), ("H3_2x2_Officeblock01", "grown"), ("3x4_Hotel01", "grown"), ("firehouse_EU", "fire house"), ("police_station_EU", "police"),
                           ("Decoration Concrete Parking Lot 01", None), ("M_Metro Island Station", "station"), ("Radio Station", None),
                           ("Fire Station", "fire house"), ("College Park U1", "grown")):
            self.assertEqual(growth.kind(name), kind, name)

    def test_homes_beside_a_factory_are_seen(self):
        far = save(10, 1, 9, OLD + [["H1 2x2 Bigfactory01", 13, 900, 20, 0], ["Combustion Plant", 14, 0, 420, 0], ["Waste Transfer Facility 01", 15, 0, 440, 0], ["Waste Transfer Facility 01", 16, 0, 20, 0]], [])
        near = save(10, 1, 9, OLD + [["H1 2x2 Bigfactory01", 13, 140, 20, 0]], [])
        typical, beside = growth.siting(far)
        self.assertEqual((dict(typical)["rubbish plant to home"], beside), (400, 0))   # a transfer facility is no factory
        self.assertEqual(growth.siting(near)[1], 1)
        self.assertEqual(growth.siting(save(1, 1, 9, [], [])), ([], None))

    def test_streets_along_the_slope_are_told_from_those_straight_up(self):
        level, up, flat = ["Basic Road", 1, 0, 0, 100, 0, 0], ["Basic Road", 2, 0, 0, 0, 300, 0], ["Basic Road", 3, 0, 0, 0, 900, 0]
        s = save(10, 1, 20, [], [level, up, flat, PIPE], slopes=[[0, 100], [0, 100], [0, 10], [0, 100]])
        self.assertEqual(growth.with_the_land(s), (0.4, 0.25))
        self.assertEqual(growth.with_the_land(save(10, 1, 20, [], [level])), (0, None), "a reading without the land makes no claim")

    def test_one_save_makes_no_claims_and_two_make_a_report_and_a_picture(self):
        a, b = save(10, 1, 20, OLD, [PIPE]), save(20, 5, 40, OLD + [[HOME, 22, 2010, 20, 0]], [PIPE, FAR_PIPE], loans=1)
        self.assertIn("at least two", growth.report([a]))
        self.assertIn("100% of 1 buildings on fresh land", growth.report([a, b]))
        drawn = growth.picture([a, b])
        self.assertEqual(drawn.count("<svg"), drawn.count("</svg>"))


if __name__ == "__main__":
    unittest.main()
