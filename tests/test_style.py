"""What can be measured in a quarter, whatever its buildings are called."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import style

TREES, PLAIN = "Medium Road Decoration Trees", "Basic Road"
ROADS = [(TREES, (0, 0), (100, 0)), (TREES, (100, 0), (200, 0)), (TREES, (200, 0), (300, 0)),
         (PLAIN, (100, 0), (100, 100)), (PLAIN, (200, 0), (200, 100)), ("Bus Line", (0, 0), (900, 0)), ("Water Pipe", (0, 0), (900, 0))]
BUILDINGS = [("Haus Sonne", (100, 20)), ("Haus Sonne", (120, 20)), ("xXx_tower_v2", (140, 20)), ("Stadtgarten", (100, 80)), ("Bahnhof", (100, 320))]


class Style(unittest.TestCase):
    """The names are those of an imaginary Workshop, because any name must do."""
    def measure(self, **said):
        return style.measure(BUILDINGS, ROADS, (150, 0), 200, **said)

    def test_first_everything_is_listed_by_its_name_and_nothing_is_sorted_into_kinds(self):
        said = style.stands(BUILDINGS, ROADS, (150, 0), 200)
        for words in ("4 buildings within 200 m", "2 x Haus Sonne", "1 x xXx_tower_v2", f"300 m {TREES}", "900 m Bus Line"):
            self.assertIn(words, said)
        self.assertNotIn("Bahnhof", said, "out of reach")

    def test_only_what_was_named_is_measured(self):
        said = self.measure(homes=["Haus*", "xXx*"], streets=[TREES, PLAIN])
        self.assertIn("3 homes: 2 x Haus Sonne, 1 x xXx_tower_v2", said)
        self.assertIn(f"{TREES} 60%, {PLAIN} 40%", said)
        self.assertNotIn("Bus Line", said)

    def test_block_size_comes_from_real_junctions(self):
        self.assertIn("junctions typically 100 m apart", self.measure(streets=[TREES, PLAIN]))

    def test_the_way_to_what_was_named_counts_from_the_homes_and_past_the_quarter(self):
        said = self.measure(homes=["Haus*"], near_to=["Stadtgarten", "Bahnhof", "Nirgendwo"])
        self.assertIn("nearest Stadtgarten: typically 63 m, at most 63 m", said)
        self.assertIn("nearest Bahnhof: typically 301 m", said)
        self.assertIn("Nirgendwo: nothing has that name", said)

    def test_a_turned_grid_is_found_and_a_curve_is_not_part_of_it(self):
        turned = [("Basic Road", (0, 0), (94, 34)), ("Basic Road", (0, 0), (-34, 94)), ("Basic Road", (0, 0), (77, 64))]
        share, turn = style.grid(turned)
        self.assertAlmostEqual(share, 2 / 3, places=1)
        self.assertLessEqual(abs(turn - 20), 4)

    def test_an_empty_field_is_no_error(self):
        self.assertIn("0 buildings", style.stands(BUILDINGS, ROADS, (5000, 5000), 100))
        self.assertIn("no such street", style.measure(BUILDINGS, ROADS, (5000, 5000), 100, streets=["*"]))


if __name__ == "__main__":
    unittest.main()
