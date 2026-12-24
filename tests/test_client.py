"""Properties of the client, checked against a stand-in for the game."""
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import city


class ClientTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for d in ("in", "out", "shots"):
            (self.root / d).mkdir()
        (self.root / "state").write_text("state=ready\nbuilding=allowed\n")

    def test_a_moment_without_the_state_file_is_not_a_missing_mod(self):
        (self.root / "state").unlink()
        (self.root / "new").write_text("state=ready\n")   # the mod, too, puts a finished file in place, never half of one
        back = threading.Timer(0.3, lambda: (self.root / "new").rename(self.root / "state"))
        back.start()
        self.addCleanup(back.join)
        city.require_city(self.root)

    def game(self, answer, requests=1):
        def serve():
            end, left = time.time() + 5, requests
            while time.time() < end:
                for req in (self.root / "in").glob("*.req"):
                    lines = req.read_text().splitlines()
                    req.unlink()
                    body = answer(lines)
                    if body is not None:
                        tmp = self.root / "out" / (req.stem + ".tmp")
                        tmp.write_text(body)
                        tmp.rename(self.root / "out" / (req.stem + ".res"))
                    left -= 1
                    if left == 0:
                        return
                time.sleep(0.01)
        t = threading.Thread(target=serve)
        t.start()
        self.addCleanup(t.join)

    def test_results_keep_order_and_multiline_text(self):
        self.game(lambda lines: "ok\ta\\nb\nrefused\tTooShort\nskipped\t\n")
        self.assertEqual(city.send(["1", "2", "3"], self.root), [("ok", "a\nb"), ("refused", "TooShort"), ("skipped", "")])

    def test_unanswered_queued_plan_never_runs_later(self):
        with self.assertRaises(city.Unreachable):
            city.send(["status"], self.root, timeout=0.2)
        self.assertEqual(list((self.root / "in").iterdir()), [])

    def test_accepted_but_silent_plan_is_reported_as_unknown(self):
        self.game(lambda lines: None)
        with self.assertRaises(city.OutcomeUnknown):
            city.send(["road x"], self.root, timeout=0.5)

    def test_nothing_is_queued_when_no_city_is_live(self):
        old = time.time() - 600
        os.utime(self.root / "state", (old, old))
        with self.assertRaises(city.Unreachable):
            city.send(["status"], self.root)
        (self.root / "state").write_text("state=failed\nreason=x\n")
        with self.assertRaises(city.Unreachable):
            city.send(["status"], self.root)
        self.assertEqual(list((self.root / "in").iterdir()), [])

    def test_messages_arrive_once_and_in_order(self):
        (self.root / "messages").mkdir()
        for name, text in (("2", "[player] second é"), ("1", "[player] first")):
            (self.root / "messages" / f"{name}.msg").write_text(text + "\n", encoding="utf-8")
        heard = []
        city.listen(self.root, lambda t, flush: heard.append(t), rounds=2)
        self.assertEqual(heard, ["[player] first", "[player] second é"])
        self.assertTrue((self.root / "listening").exists())

    def test_a_multiline_answer_is_one_command(self):
        seen = []
        self.game(lambda lines: seen.extend(lines) or "ok\tsaid\n")
        city.say('two "parks"\ndone', self.root)
        self.assertEqual(seen, ['say two "parks"\\ndone'])

    def test_grid_is_connected_and_has_no_repeated_street(self):
        roads = [tuple(map(float, l.rsplit(" ", 4)[1:])) for l in city.grid("Basic Road", -100, 50, 3, 2, 96, 80)]
        self.assertEqual(len(roads), 3 * 3 + 4 * 2)
        self.assertEqual(len({frozenset([r[:2], r[2:]]) for r in roads}), len(roads))
        built = {roads[0][:2]}
        for r in roads:
            self.assertTrue(r[:2] in built or r[2:] in built, r)
            built |= {r[:2], r[2:]}

    def test_overlay_is_closed_even_when_the_shot_fails(self):
        seen = []

        def answer(lines):
            seen.extend(lines)
            return "\n".join(("refused\tno" if line.startswith("look") else "ok\tdone") for line in lines)

        self.game(answer, requests=3)
        with self.assertRaises(city.Unreachable):
            city.overlay("Electricity", 0, 0, root=self.root)
        self.assertEqual((seen[0], seen[-1]), ("overlay Electricity", "overlay None"))

    def test_a_question_shows_that_an_answer_is_awaited_and_an_old_mod_does_not_mind(self):
        seen = []

        def answer(lines):
            seen.extend(lines)
            return "refused\tunknown command" if lines[0].startswith("doing") else "ok\tsaid"

        self.game(answer, requests=3)
        city.say("Done.", self.root)
        city.say("Coal or wind?", self.root)
        self.assertEqual(seen, ["say Done.", "say Coal or wind?", "doing Waiting for your answer"])

    def test_a_question_travels_with_its_answers_on_one_line(self):
        seen = []

        def answer(lines):
            seen.extend(lines)
            return "ok\tasked"

        self.game(answer, requests=2)
        city.ask("Build it?\nIt costs 5,040.", ["Yes,\tbuild", "Wait"], True, self.root)
        self.assertEqual(seen, ["ask many\tBuild it?\\nIt costs 5,040.\tYes, build\tWait", "doing Waiting for your answer"])

    def test_a_helper_that_may_only_look_cannot_change_speak_or_move_the_view(self):
        seen = []

        def answer(lines):
            seen.extend(lines)
            return "\n".join("ok\t1" for _ in lines)

        self.game(answer, requests=1)
        with mock.patch.dict(os.environ, {"CITY_LOOK_ONLY": "1"}):
            for line in ('place "Wind Turbine" 0 0', "time 3", "say hello", "ask one\tA?\tB\tC", "look 0 0", "road x"):
                with self.assertRaises(city.Unreachable):
                    city.send(["status", line], self.root)
            city.doing("Busy", self.root)
            city.send(["status"], self.root)
        self.assertEqual(seen, ["status"])

    def test_the_view_is_aimed_again_in_the_same_moment_as_the_shot(self):
        batches = []

        def answer(lines):
            batches.append(lines)
            if "shot" in lines:
                (self.root / "shots" / "a.png").write_bytes(b"png")
            return "\n".join("ok\tfile=a.png" for _ in lines)

        self.game(answer, requests=2)
        city.shot(5, 6, root=self.root)
        self.assertEqual([line.split()[0] for line in batches[-1]], ["look", "shot"])

    def test_a_city_larger_than_one_listing_is_read_completely(self):
        town = [(i, 100 * i - 4800, 70 * i - 4800) for i in range(1, 96)]

        def part(line):
            x1, z1, x2, z2 = map(float, line.split()[1:])
            rows = [f"{i} | House | {x},{z} | None" for i, x, z in town if x1 <= x <= x2 and z1 <= z <= z2]
            more = [f"({len(rows) - 20} more not shown; narrow the area or filter)"] if len(rows) > 20 else []
            return "ok\t" + "\\n".join(["id | name | x,z | problems"] + rows[:20] + more)

        def answer(lines):
            return "\n".join(map(part, lines))

        self.game(answer, requests=10 ** 6)
        self.assertEqual([int(row[0]) for row in city.buildings(self.root)], [i for i, _, _ in town])


if __name__ == "__main__":
    unittest.main()
