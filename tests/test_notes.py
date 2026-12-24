"""What the player wanted must reach a session that knows nothing: found by the city itself, in their words, and honest about another save."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import notes


def status(name="Smoke Town", date="2031-10-22", game="aaaa1111-x", people=300):
    return f"city={name} date={date}" + (f" game={game}" if game else "") + f" paused=True\npopulation={people} happiness=50"


class NotesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_a_new_session_reads_the_players_words_in_order(self):
        self.assertIn("no notebook yet", notes.show(status(), self.root))
        notes.note("An oil city under its own smoke", status(), self.root, wants=True)
        notes.note("Refinery in the middle, because they want it dirty.", status(date="2031-11-01"), self.root)
        notes.note('No "parks" at all', status(date="2031-12-01"), self.root, wants=True)
        text = notes.show(status(date="2032-01-01"), self.root)
        self.assertLess(text.index("under its own smoke"), text.index('No "parks" at all'))
        self.assertLess(text.index('No "parks" at all'), text.index("## Agreed"))   # the wishes stay together, before what follows
        self.assertIn("because they want it dirty", text)
        self.assertNotIn("CAREFUL", text)
        self.assertIn("has a notebook", notes.pointer(status(), self.root))

    def test_an_older_save_does_not_believe_what_has_not_happened(self):
        notes.note("Built the harbour", status(date="2031-05-01"), self.root)
        notes.note("The harbour burned down", status(date="2033-01-01"), self.root)
        text = notes.show(status(date="2032-01-01"), self.root)
        self.assertIn("CAREFUL: this save is from 2032-01-01, and 1 entries", text)
        self.assertIn("Built the harbour", text)
        self.assertNotIn("burned down", text)

    def test_the_city_is_known_by_the_games_number_not_by_its_name(self):
        notes.note("mine", status(), self.root, wants=True)
        self.assertIn("mine", notes.show(status(name="Renamed"), self.root))
        self.assertIn("no notebook yet", notes.show(status(game="bbbb2222-y"), self.root))
        notes.note("another", status(game="bbbb2222-y"), self.root, wants=True)
        self.assertNotIn("another", notes.show(status(), self.root))

    def test_a_notebook_from_an_older_mod_is_taken_over(self):
        notes.note("first", status(game=""), self.root, wants=True)
        notes.note("second", status(), self.root)
        self.assertEqual(notes.identity(notes.folder_of(status(), self.root)), "aaaa1111-x")
        self.assertIn("first", notes.show(status(), self.root))

    def test_a_tool_writes_only_into_a_notebook_that_was_begun(self):
        notes.went("ran", status(), self.root)
        self.assertFalse(notes.shelf(self.root).exists())
        notes.note("begun", status(), self.root, wants=True)
        notes.went("Time ran for 9 days", status(), self.root)
        self.assertIn("Time ran for 9 days", notes.show(status(), self.root))

    def test_an_inspection_falls_due_by_the_games_calendar_and_not_for_a_later_one(self):
        self.assertEqual(notes.overdue(status(), self.root, 13), "")   # nobody has begun a notebook
        notes.note("begun", status(date="2031-01-01"), self.root)
        self.assertEqual(notes.overdue(status(date="2031-03-01"), self.root, 13), "")
        self.assertIn("none yet", notes.overdue(status(date="2031-04-10"), self.root, 13))
        notes.note(notes.INSPECTION + "two proposals, one built", status(date="2031-04-10"), self.root)
        self.assertEqual(notes.overdue(status(date="2031-06-01"), self.root, 13), "")
        self.assertIn("the last was 14 weeks ago", notes.overdue(status(date="2031-07-20"), self.root, 13))
        self.assertIn("none yet", notes.overdue(status(date="2031-04-09"), self.root, 13))   # an older save: that inspection has not happened
        self.assertEqual(notes.overdue(status(date="2039-01-01"), self.root, 0), "")   # switched off
        self.assertIn("INSPECTION DUE", notes.show(status(date="2031-07-20"), self.root, 13))

    def test_what_a_person_changed_in_the_brief_stays(self):
        notes.note("one", status(), self.root, wants=True)
        page = notes.folder_of(status(), self.root) / "brief.md"
        page.write_text("# My own page\n\nI wrote this.\n")
        notes.note("two", status(), self.root, wants=True)
        self.assertIn("I wrote this.", page.read_text())
        self.assertIn('"two"', page.read_text())


if __name__ == "__main__":
    unittest.main()
