"""The city piece by piece must add up to the whole, whatever the buildings are."""
import sys
import unittest
import xml.etree.ElementTree as xml
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import quarters

PEOPLE = quarters.read_people([
    ("1", "Residential/ResidentialLow", "1", "-10,10", "2/3", "1 1 2 0 4", "1", "0/0"),
    ("2", "Residential/ResidentialHigh", "2", "10,10", "1/1", "0 0 2 0 0", "0", "0/0"),
    ("3", "Industrial/None", "1", "390,10", "0/0", "0 0 0 0 0", "0", "5/20"),
    ("4", "Education/None", "1", "20,20", "0/0", "0 0 0 0 0", "0", "9/8")])
STREETS = quarters.read_traffic([("7", "Alte Gasse", "0,0", "100,0", "35", "10"), ("8", "Alte Gasse", "300,0", "390,0", "90", "10")])


class Quarters(unittest.TestCase):
    def test_every_figure_adds_up(self):
        total = {name: sum(f[name] for *_, f in PEOPLE) for name in quarters.COUNTS}
        self.assertEqual((total["people"], total["seniors"], total["homes"], total["empty-homes"], total["without-work"]), (10, 4, 4, 1, 1))
        self.assertEqual((total["jobs"], total["open-jobs"]), (28, 15), "more workers than places leave no job open")

    def test_the_table_loses_nobody_and_puts_things_where_they_are(self):
        for size in (50, 400, 5000):
            rows = [r.split(" | ") for r in quarters.table(PEOPLE, STREETS, size).splitlines()[2:] if " | " in r]
            self.assertEqual(sum(int(r[1]) for r in rows), 10)
            self.assertEqual(sum(int(r[4].split()[0]) for r in rows), 28)
        said = quarters.table(PEOPLE, STREETS, 400)
        self.assertIn("-400,0 | 8 | 25 50 | 3 1 | 0 0 | 1 | 0", said)
        self.assertLess(said.index("90% Alte Gasse"), said.index("35% Alte Gasse"))

    def test_each_picture_shows_one_figure_with_its_key(self):
        view = quarters.around(PEOPLE, STREETS)
        for figure, spread, words in (("open-jobs", None, "15 in 1 buildings"), ("traffic", None, "83 to 100% full"), ("LandValue", {(0, 0): 0, (40, 0): 30}, "Land value")):
            text = quarters.draw(figure, view, STREETS, PEOPLE, spread)
            shown = " ".join(t.text or "" for t in xml.fromstring(text).iter("{http://www.w3.org/2000/svg}text"))
            self.assertIn(words, shown)
            self.assertEqual("<circle" in text, figure == "open-jobs")

    def test_a_city_with_nothing_in_it_is_told_and_no_crash(self):
        self.assertEqual(len(quarters.table([], []).splitlines()), 3)
        self.assertRaises(quarters.town.Stopped, quarters.around, [], [])

    def test_levels_tell_how_far_each_kind_has_come_and_what_is_missing(self):
        rows = [("1", "Industrial/IndustrialGeneric", "1"), ("2", "Industrial/IndustrialGeneric", "1"), ("3", "Residential/ResidentialLow", "3"), ("4", "Residential/ResidentialLow", "2")]
        told = {"1": "level=1 happiness=90 health=1\nto improve: More services. They help.", "2": "level=1 happiness=70\nto improve: More services. They help.", "3": "level=3 happiness=80\nto improve: "}
        text = quarters.levels(rows, told)
        self.assertIn("Industrial: 2 buildings, level 1: 2; happiness 80\n  2 at level 1: More services\n", text)
        self.assertIn("Residential: 1 buildings, level 3: 1; happiness 80", text)   # a building that did not answer is not counted
        self.assertIn("nothing has grown", quarters.levels([], {}))


if __name__ == "__main__":
    unittest.main()
