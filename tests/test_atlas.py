"""The proposal is the same on the map and on the ground, and both can be read."""
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as xml
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import atlas
import town

PLAN = {"title": "A < B & C", "areas": [{"name": 'The "green": quiet', "phase": 1, "kind": "park", "points": [[0, 0], [90, 0], [90, 90]]}],
        "lanes": [{"name": "Farm Road", "phase": 2, "points": [[0, 0], [50, 50], [90, 0]]}], "spots": [{"name": "Plaza", "phase": 1, "at": [10, 10]}]}


class AtlasTest(unittest.TestCase):
    def test_map_is_valid_and_names_every_item(self):
        land = {(x, z): 100 + x for x in range(0, 101, 50) for z in range(0, 101, 50)}
        none = {p: 0 for p in land}
        text = atlas.draw([0, 0, 100, 100], land, {(0, 0)}, none, none, none, [((0, 0), (50, 50), True)], [((0, 0, 100, 100), True)], PLAN)
        words = " ".join(t.text or "" for t in xml.fromstring(text).iter("{http://www.w3.org/2000/svg}text"))
        for part in ("A < B & C", "Farm Road", "Plaza", "Phase 1", "Phase 2"):
            self.assertIn(part, words)

    def test_a_road_is_what_the_game_files_under_roads_whatever_its_name(self):
        game = {"Alte Gasse": "Road/None", "Road Side Pipe": "Water/None", "Alte Gasse Nord": "Beautification/None"}
        def send(lines, *_):
            return [("ok", "name | service | cost | state" + "".join(f"\n{n} | {kind} | 1 | unlocked" for n, kind in game.items() if line.split('"')[1] in n)) for line in lines]
        with mock.patch.object(atlas.city, "send", send):
            self.assertEqual(atlas.declared_roads({*game, "Unheard Of"}), {"Alte Gasse"})

    def test_streets_of_one_name_share_one_number_on_both(self):
        rows = [{"name": "Rows", "phase": 1, "points": [[0, z], [90, z]]} for z in (10, 20, 30)]
        plan = dict(PLAN, lanes=rows)
        lines = atlas.sketch_lines(plan)
        self.assertEqual(sum(line.startswith("sketch-line") for line in lines), 3)
        self.assertEqual([re.search(r'"(\d+)', n).group(1) for n in lines if n.startswith("sketch-note")], ["1", "2", "3"])
        land = {(x, z): 100 for x in range(0, 101, 50) for z in range(0, 101, 50)}
        none = {p: 0 for p in land}
        self.assertEqual(atlas.draw([0, 0, 100, 100], land, set(), none, none, none, [], [], plan).count("<circle"), 3)

    def test_sketch_starts_clean_and_numbers_like_the_map(self):
        lines = atlas.sketch_lines(PLAN)
        self.assertEqual(lines[0], "sketch-clear")
        notes = [line for line in lines if line.startswith("sketch-note")]
        self.assertEqual([re.search(r'"(\d+)', n).group(1) for n in notes], ["1", "2", "3"])
        self.assertTrue(all(line.count('"') in (0, 2) for line in lines))
        self.assertTrue(all(verb.startswith("sketch-") for verb in lines))

    def test_a_kind_of_area_that_cannot_be_drawn_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "plan.json"
            path.write_text('{"areas": [{"name": "Market", "kind": "commercial", "points": []}]}')
            with self.assertRaisesRegex(town.Stopped, "commercial.*shop"):
                atlas.load(path)


if __name__ == "__main__":
    unittest.main()
