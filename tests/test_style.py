"""What the style of a quarter must tell, on a made-up quarter."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import style

TREES, PLAIN = "Medium Road Decoration Trees", "Basic Road"
ROADS = [(TREES, (0, 0), (100, 0)), (TREES, (100, 0), (200, 0)), (TREES, (200, 0), (300, 0)),
         (PLAIN, (100, 0), (100, 100)), (PLAIN, (200, 0), (200, 100)), ("Bus Line", (0, 0), (900, 0)), ("Water Pipe", (0, 0), (900, 0))]
BUILDINGS = [("L5 4x4 Villa07", (100, 20)), ("L1 3x2 Detached04", (120, 20)), ("H5_2x2_Blockhouse01", (140, 20)),
             ("H3_2x2_CommercialBlockhouse", (150, 20)), ("Regular Park", (100, 80)), ("Decoration Concrete Parking Lot 01", (101, 21)),
             ("Liberal Arts Path", (101, 22)), ("M_Metro Bypass Station", (100, 320)), ("M_Metro Bypass Station sub1 1", (100, 30))]


class Style(unittest.TestCase):
    def setUp(self):
        self.said = style.describe(BUILDINGS, ROADS, (150, 0), 400)

    def test_homes_are_told_apart_and_shops_are_not_homes(self):
        self.assertIn("homes: 66% house, 33% apartments", self.said)

    def test_only_streets_count_as_streets(self):
        self.assertIn(f"{TREES} 60%, {PLAIN} 40%", self.said)
        self.assertIn("60% of street length has trees", self.said)

    def test_block_size_comes_from_real_junctions(self):
        self.assertIn("junctions typically 100 m apart", self.said)

    def test_a_turned_grid_is_found_and_a_curve_is_not_part_of_it(self):
        turned = [("Basic Road", (0, 0), (94, 34)), ("Basic Road", (0, 0), (-34, 94)), ("Basic Road", (0, 0), (77, 64))]
        share, turn = style.grid(turned)
        self.assertAlmostEqual(share, 2 / 3, places=1)
        self.assertLessEqual(abs(turn - 20), 4)

    def test_car_parks_and_parts_of_buildings_are_not_parks_or_stations(self):
        self.assertIn("nearest park or plaza: 63 m", self.said)
        self.assertIn("nearest station: 301 m", self.said)

    def test_an_empty_field_has_no_style(self):
        self.assertIn("too little stands here", style.describe(BUILDINGS, ROADS, (5000, 5000), 400))


if __name__ == "__main__":
    unittest.main()
