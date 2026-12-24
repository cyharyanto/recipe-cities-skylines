"""The listener must neither lose nor repeat what the player wrote, and must not claim that someone is there."""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"
sys.path.insert(0, str(SCRIPTS))
import city
import ear


class EarTest(unittest.TestCase):
    def setUp(self):
        kept = tempfile.TemporaryDirectory()
        self.addCleanup(kept.cleanup)
        self.nest, self.root = Path(kept.name) / "nest", Path(kept.name) / "bridge"
        self.nest.mkdir()
        (self.root / "messages").mkdir(parents=True)
        patch = mock.patch.dict(os.environ, {"CITY_EAR": str(self.nest)})
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, text, mode="a"):
        with (self.nest / "events").open(mode) as f:
            f.write(text)

    def heard(self, patience=1):
        said = io.StringIO()
        with mock.patch.object(ear, "alive", lambda _: True), contextlib.redirect_stdout(said):
            ear.wait(self.nest, patience)
        return said.getvalue().splitlines()

    def test_everything_is_told_once_and_in_order(self):
        self.write("[player] one\n[health] two\n")
        self.assertEqual(self.heard(), ["[player] one", "[health] two"])
        self.write("[player] three\n")
        self.assertEqual(self.heard(), ["[player] three"])

    def test_a_line_that_is_still_being_written_waits_until_it_is_whole(self):
        self.write("[player] hel")
        self.assertEqual(self.heard(), [])
        self.write("lo\n")
        self.assertEqual(self.heard(), ["[player] hello"])

    def test_a_new_file_is_read_from_its_start(self):
        self.write("[player] a long message from before\n")
        self.heard()
        self.write("[player] new\n", "w")
        self.assertEqual(self.heard(), ["[player] new"])

    def test_a_city_that_opens_or_closes_wakes_once_but_a_restarted_watcher_does_not(self):
        self.write("[bridge] state=ready building=locked\n")
        self.assertEqual(self.heard(), ["[bridge] state=ready building=locked"])
        self.write("[bridge] state=ready building=allowed\n")
        self.assertEqual(self.heard(), [])
        self.write("[bridge] state=no-city\n")
        self.assertEqual(self.heard(), ["[bridge] state=no-city"])

    def test_unread_messages_are_counted_wherever_they_are(self):
        (self.root / "messages" / "1.msg").write_text("hello")
        self.write("[player] there\n[health] fire\n")
        self.assertEqual(city.unheard(self.root), 2)

    def test_the_chat_box_shows_claude_only_while_someone_reads(self):
        for there in (False, True):
            city.listen(self.root, out=lambda *a, **k: None, rounds=1, attended=lambda: there)
            self.assertEqual((self.root / "listening").exists(), there)
        self.assertFalse(ear.attended(self.nest))
        (self.nest / "attended").touch()
        self.assertTrue(ear.attended(self.nest))
        os.utime(self.nest / "attended", (0, 0))
        self.assertFalse(ear.attended(self.nest))

    def keep(self, watcher, runs):
        with mock.patch.object(ear, "HERE", self.nest), mock.patch.object(ear, "game_runs", runs), mock.patch.object(ear.time, "sleep", lambda s, real=time.sleep: real(0.05)):
            (self.nest / "watch.sh").write_text("#!/bin/bash\n" + watcher)
            (self.nest / "watch.sh").chmod(0o755)
            ear.keep(self.nest, self.root)
        return (self.nest / "events").read_text()

    def test_the_listener_lives_until_the_game_is_shut_down_and_leaves_nothing_running(self):
        asked = []
        said = self.keep("sleep 300 & echo $! > " + str(self.nest / "child") + "; wait", lambda: asked.append(1) or len(asked) < 20)
        self.assertEqual(len(asked), 20)
        self.assertIn("shut down", said)
        child = int((self.nest / "child").read_text())
        time.sleep(0.2)
        state = Path(f"/proc/{child}/stat")
        self.assertTrue(not state.exists() or state.read_text().split()[2] == "Z")

    def test_started_before_the_game_it_waits_for_it_only_while_someone_waits_too(self):
        (self.nest / "attended").touch()
        asked = []
        said = self.keep("sleep 300", lambda: asked.append(1) or 5 < len(asked) < 9)
        self.assertEqual(len(asked), 9)
        self.assertIn("shut down", said)
        (self.nest / "attended").unlink()
        self.assertIn("was not started", self.keep("sleep 300", lambda: False))

    def test_a_listener_that_breaks_says_so(self):
        self.assertIn("start ear.py again", self.keep("exit 1", lambda: True))

    def test_there_is_only_one_listener(self):
        code = "import fcntl,sys,time; f=open(sys.argv[1],'a'); fcntl.flock(f,2); print('held',flush=True); time.sleep(30)"
        other = subprocess.Popen([sys.executable, "-c", code, self.nest / "lock"], stdout=subprocess.PIPE)
        self.addCleanup(other.stdout.close)
        self.addCleanup(other.wait)
        self.addCleanup(other.kill)
        other.stdout.readline()
        self.assertTrue(ear.alive(self.nest))
        ear.keep(self.nest, self.root)
        self.assertFalse((self.nest / "events").exists())


if __name__ == "__main__":
    unittest.main()
