"""Following the player: what changed is told once and truly, the player knows about it, and nobody else acts on the city meanwhile."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import city
import record

EMPTY = {k: {} for k in ("road", "building", "tile", "district", "line", "loan", "lever", "zone", "clock", "view")}


class CompareTest(unittest.TestCase):
    def changes(self, was, now):
        return [(e["what"], e["did"], e.get("name")) for e in record.compare({**EMPTY, **was}, {**EMPTY, **now})]

    def test_a_city_that_stands_still_has_no_news(self):
        same = {"road": {"1": ("Road", "0,0", "80,0")}, "building": {"7": ("House", "3,4")}}
        self.assertEqual(self.changes(same, same), [])

    def test_a_number_that_the_game_gives_again_is_another_thing(self):
        self.assertEqual(self.changes({"building": {"7": ("House", "3,4")}}, {"building": {"7": ("Clinic", "900,4")}}), [("building", "removed", "House"), ("building", "added", "Clinic")])

    def test_another_name_on_the_same_spot_is_a_change(self):
        self.assertEqual(self.changes({"road": {"1": ("Road", "0,0", "80,0")}}, {"road": {"1": ("Avenue", "0,0", "80,0")}}), [("road", "changed", "Avenue")])

    def test_what_grows_is_not_taken_for_the_players_work(self):
        event = {"what": "building", "did": "added", "id": "1", "name": "[Workshop] X", "at": ["0,0"]}
        self.assertFalse(record.players({**event, "kind": "Residential/ResidentialLow"}))
        self.assertTrue(record.players({**event, "kind": "Education/None"}))
        self.assertTrue(record.players({**event, "kind": ""}))   # unknown: rather tell the assistant once too often


class Game:
    """A small city that answers like the mod."""
    def __init__(self, root, old=False):
        self.root, self.old, self.roads, self.budget, self.name, self.seen = root, old, ["1 | Road | 0,0 | 80,0"], 100, "Lake Town", []
        for d in ("in", "out", "shots", "messages"):
            (root / d).mkdir()
        (root / "state").write_text("state=ready\nbuilding=locked\n")
        self.on = True
        threading.Thread(target=self.serve, daemon=True).start()

    def reply(self, line):
        self.seen.append(line)
        table = {"status": f"city={self.name} date=2030-01-02 paused=False speed=2 money=500", "stats": "name used capacity\nwater 5 10\nname value\npopulation 300", "tiles": "x z state\n2 2 owned -",
                 "districts": "id | name | people | policies\n0 | (whole city) | 300 | -", "lines": "id | kind | number | stops", "loans": "bank | state\n1 | available",
                 "map-roads": "id | name | a | b\n" + "\n".join(self.roads), "map-buildings": "id | name | x,z | problems\n7 | House | 3,4 | None", "map-people": "id | kind\n7 | Residential/ResidentialLow",
                 "levers": f"lever | percent\nbudget Education | {self.budget}/{self.budget}", "view": "10,20 size=300", "map-zones": "square | x,z | kind | cells\n500 | 40,40 | ResidentialLow | 12", "say": "said", "doing": "shown"}
        verb = line.split()[0]
        return "refused\tunknown command" if self.old and verb in ("levers", "view", "map-zones") else "ok\t" + table[verb].replace("\n", "\\n")

    def serve(self):
        while self.on:
            for req in sorted((self.root / "in").glob("*.req")):
                lines = req.read_text().splitlines()
                req.unlink()
                draft = self.root / "out" / (req.stem + ".tmp")
                draft.write_text("\n".join(map(self.reply, lines)) + "\n")
                draft.rename(self.root / "out" / (req.stem + ".res"))
            time.sleep(0.01)


class FollowTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = self.home / "bridge"
        self.root.mkdir()
        patch = mock.patch.dict(os.environ, {"CITY_EAR": str(self.home / "ear")})
        patch.start()
        self.addCleanup(patch.stop)

    def follow(self, old=False):
        """Starts a recording with the recorder in a thread instead of a process of its own."""
        self.game = Game(self.root, old)
        self.addCleanup(setattr, self.game, "on", False)
        with mock.patch.object(record.subprocess, "Popen") as run:
            record.start(self.home / "recordings", self.root)
        path = Path(run.call_args[0][0][-1])
        self.recorder = threading.Thread(target=record.keep, args=(path, self.root, 0.05), daemon=True)
        with mock.patch.object(record, "SHARE", 0):
            self.recorder.start()
            self.until(path, "stands")
        self.addCleanup(self.stop)
        return path

    def stop(self):
        record.marker(self.root).unlink(missing_ok=True)
        self.recorder.join(10)

    def until(self, path, what):
        end = time.time() + 10
        while time.time() < end:
            events = [json.loads(line) for line in path.read_text().splitlines() if line.endswith("}")]
            if any(e["what"] == what for e in events):
                return events
            time.sleep(0.05)
        self.fail(f"no '{what}' was recorded")

    @mock.patch.object(record, "SHARE", 0)
    def test_the_player_is_told_and_their_work_is_written_down(self):
        path = self.follow()
        self.assertTrue(any(line.startswith("say ") and "record" in line for line in self.game.seen))
        self.game.roads.append("2 | Avenue | 80,0 | 80,60")
        self.until(path, "road")
        self.game.budget = 120
        self.until(path, "lever")
        text = record.wait(self.root, 0)
        self.assertIn("road added: 1 Avenue, 60 m, at 80,30", text)
        self.assertIn("lever budget Education: 100/100 -> 120/120", text)
        self.stop()
        self.assertNotIn("Avenue", record.wait(self.root, 0))   # told once
        self.assertIn("Avenue", record.read(path))              # and kept

    @mock.patch.object(record, "SHARE", 0)
    def test_nobody_else_acts_on_the_city_while_the_player_is_followed(self):
        self.follow()
        for line in ("time 3", 'road "Basic Road" 0 0 9 9', "look 0 0", "save", "overlay Traffic", "milestone-window open"):
            with self.assertRaisesRegex(city.Unreachable, "you follow along"):
                city.send([line], self.root)
        city.send(["say A bus could help here."], self.root)
        self.stop()
        self.assertFalse(city.recording(self.root))

    @mock.patch.object(record, "SHARE", 0)
    def test_an_older_mod_still_tells_about_roads_and_buildings(self):
        path = self.follow(old=True)
        self.game.roads.append("2 | Avenue | 80,0 | 80,60")
        self.until(path, "road")

    @mock.patch.object(record, "SHARE", 0)
    def test_another_city_does_not_go_into_the_same_recording(self):
        path = self.follow()
        self.game.name = "Hill Town"
        events = self.until(path, "end")
        self.assertEqual(events[-1]["city"], "Lake Town")
        self.recorder.join(10)
        self.assertFalse(city.recording(self.root))

    def test_nothing_is_recorded_when_the_player_could_not_be_told(self):
        self.game = Game(self.root)
        self.addCleanup(setattr, self.game, "on", False)
        with mock.patch.object(city, "say", lambda text, root: [("refused", "no box")]), self.assertRaises(city.Unreachable):
            record.start(self.home / "recordings", self.root)
        self.assertFalse(city.recording(self.root))


if __name__ == "__main__":
    unittest.main()
