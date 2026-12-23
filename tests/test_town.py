"""The whole jobs, against a stand-in for the game that records what it was asked."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import city
import town

LANE = [(0, 0), (100, 0), (100, 100), (200, 100)]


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
        sent = self.play(lambda line: ("ok", "changed=3 usable=4"))
        town.street("Gravel Road", LANE, "ResidentialLow")
        kinds = [batch[0].split()[0] + " " + batch[0].split('"')[1] if '"' in batch[0] else batch[0].split()[0] for batch in sent]
        self.assertEqual(kinds[:3], ["test-road Gravel Road", "road Gravel Road", "road Water Pipe"])
        self.assertEqual(set(kinds[3:]), {"zone"})
        self.assertEqual([l.replace("Gravel Road", "Water Pipe") for l in sent[1]], sent[2])

    def test_street_builds_nothing_when_any_part_is_refused(self):
        sent = self.play(lambda line: ("refused", "SlopeTooSteep") if "bend=100,100" in line else ("ok", ""))
        with self.assertRaises(town.Stopped):
            town.street("Basic Road", LANE)
        self.assertEqual(len(sent), 1)

    def test_first_builds_once_at_the_first_accepted_spot(self):
        sent = self.play(lambda line: ("ok", "cost=1") if " 5 6" in line or " 7 8" in line else ("refused", "ObjectCollision"))
        town.first('place "Regular Park"', [(1, 2), (5, 6), (7, 8)])
        self.assertEqual([b[0] for b in sent if not b[0].startswith("test-")], ['place "Regular Park" 5 6'])

    def test_sites_are_the_strongest_that_fit_and_nothing_is_built(self):
        wind = "columns x from 0 every 100\nz=100: 10 90 0\nz=0: 50 80 70"
        sent = self.play(lambda line: ("ok", wind) if line.startswith("resources") else
                         ("refused", "ObjectCollision") if " 100 100" in line else ("ok", "cost=6000"))
        found = town.best_sites("Wind Turbine", "Wind", (0, 0, 200, 100), count=2)
        self.assertEqual([row.split()[0] for row in found.splitlines()], ["100,0", "200,0"])
        self.assertTrue(all(b[0].startswith(("resources", "test-")) for b in sent))

    def test_wire_moves_a_pole_but_never_splits_the_line(self):
        self.play(lambda line: ("refused", "ObjectCollision") if line.split('" ')[1].split()[2:] == ["200", "0"] else ("ok", "cost=10"))
        said = town.wire([(0, 0), (200, 0), (400, 0)])
        built = []
        sent = self.play(lambda line: ("refused", "ObjectCollision") if line.split('" ')[1].split()[2:] == ["200", "0"] else ("ok", "cost=10"))
        town.wire([(0, 0), (200, 0), (400, 0)])
        built = [b[0].split('" ')[1].split() for b in sent if b[0].startswith("road")]
        self.assertEqual(built[0][2:], built[1][:2])
        self.assertNotEqual(built[0][2:], ["200", "0"])
        self.assertIn("cost 20", said)

    def test_first_passes_over_a_spot_that_would_cost_a_home(self):
        sent = self.play(lambda line: ("refused", "this would replace 1 building(s): a house") if " 0 0" in line else ("ok", "cost=5"))
        town.first('place "School"', [(0, 0), (80, 0)])
        self.assertEqual([b for b in sent if b[0].startswith("place")], [['place "School" 80 0']])

    def test_price_adds_up_without_building_and_lists_every_refusal(self):
        sent = self.play(lambda line: ("refused", "OutOfArea") if "9000" in line else ("ok", "cost=120 from=0,0"))
        self.assertEqual(town.price(['road "Basic Road" 0 0 50 0', "zone ResidentialLow 0 0 9 9", 'place "Water Tower" 5 5']), "2 pieces, cost 240")
        with self.assertRaisesRegex(town.Stopped, "(?s)2 of 3 .*cost 120.*9000 1.*9000 2"):
            town.price(["place A 9000 1", "place B 1 1", "place C 9000 2"])
        self.assertTrue(all(batch[0].startswith("test-") for batch in sent))


if __name__ == "__main__":
    unittest.main()
