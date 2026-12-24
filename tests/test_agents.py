"""The helpers exist twice, for Pi and for Claude Code. They must say the same, stay limited, and leave the building to one."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent


def field(text, name):
    return re.search(rf"^{name}: (.*)$", text, re.M).group(1)


class Agents(unittest.TestCase):
    def test_both_versions_of_a_helper_say_the_same_and_name_a_brief_that_exists(self):
        for name in re.findall(r"[\w-]+", field((ROOT / "agents/agent.yaml").read_text(), "subagents")):
            pi, claude = (ROOT / f"agents/{name}.yaml").read_text(), (ROOT / f".claude/agents/{name}.md").read_text()
            self.assertEqual(field(pi, "description"), field(claude, "description"))
            self.assertEqual(" ".join(pi.split("content: |")[1].split()), " ".join(claude.split("---\n", 2)[2].split()))
            self.assertEqual(sorted(re.findall(r"\w+", field(pi, "tools"))), sorted(re.findall(r"\w+", field(claude, "tools").lower())))
            brief = re.search(r"references/[\w-]+\.md", pi).group(0)
            self.assertIn("CITY_LOOK_ONLY=1", (ROOT / "skills/play-cities-skylines" / brief).read_text())
            self.assertIn("CITY_LOOK_ONLY=1", pi)

    def test_who_plays_does_not_get_the_tools_or_the_helper_for_developing(self):
        player = (ROOT / "agents/agent.yaml").read_text()
        self.assertNotIn("edit", field(player, "tools"))
        self.assertNotIn("developer", field(player, "subagents"))


if __name__ == "__main__":
    unittest.main()
