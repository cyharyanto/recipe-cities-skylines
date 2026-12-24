"""What the check-up must tell, on made-up cities."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/play-cities-skylines/scripts"))
import checkup

STATS = """name used capacity
electricity 500 1000
water 900 1000
sewage 1100 1000
heating 0 0
landfill 80 80
jails 10 100
name value
population 10000
jobs 4000
employed 3500
children 400
seniors 3000
births 10
deaths 30
waiting-for-hearse 7
cremation-capacity 0
unemployment 12
unemployed-uneducated 100
unemployed-educated 0
unemployed-well-educated 100
unemployed-highly-educated 800
open-jobs-shops 50
open-jobs-industry 400
open-jobs-offices 0
open-jobs-services 0
happiness 80
health 70
crime 5
traffic-flow 75"""


def history(**rows):
    return "name | from | to | values" + "".join(f"\n{n} | 2020-01-01 | 2024-01-01 | " + " ".join(map(str, v)) for n, v in rows.items())


class CheckUp(unittest.TestCase):
    def test_the_tightest_limit_comes_first_and_says_how_far_it_lasts(self):
        limits, v = checkup.read_stats(STATS)
        rows = checkup.room(limits, v["population"])
        self.assertEqual([name for _, _, name in rows], ["sewage", "water", "electricity", "jails"])
        self.assertEqual(rows[1][1], 11111)

    def test_growth_lists_only_what_would_be_short(self):
        limits, _ = checkup.read_stats(STATS)
        self.assertEqual(checkup.missing(limits, 10000, 12000), [("water", 80), ("sewage", 320)])

    def test_what_people_want_and_the_city_lacks_is_named_but_is_no_shortage(self):
        said = checkup.report(STATS.replace("heating 0 0", "heating 5 0") + "\nhigh-school 181 0\nuniversity 0 0", extra=9000)
        self.assertIn("high school places: 181 wanted, and the city has none", said)
        self.assertNotIn("university", said)
        self.assertNotIn("heating short", said)

    def test_ages_schooling_work_and_weather_are_told_as_they_are(self):
        said = checkup.report(STATS + "\nteens 600\nyoung-adults 3000\nadults 3000\nworkers-uneducated 80\nworkers-educated 20\ntemperature 24\ncoldest 1")
        for words in ("30% seniors", "10 born, 30 died; 7 wait for a hearse", "80% uneducated, 20% educated", "800 highly educated", "400 industry",
                      "500 people would still have none", "24 degrees now; the coldest of this climate is 1", "landfill space: 100% full"):
            self.assertIn(words, said)

    def test_what_the_city_wants_comes_before_all_other_figures(self):
        said = checkup.report(STATS, status="city=A\ndemand residential=24 commercial=50 workplace=-3\n")
        self.assertIn("homes 24, shops 50, workplaces -3", said)
        self.assertLess(said.index("Wanted"), said.index("In use"))

    def test_one_blocked_street_shows_although_the_average_is_good(self):
        rows = [(str(i), "Lane", "0,0", "9,9", str(i), "0") for i in range(10)] + [("77", "Gate Road", "1,1", "2,2", "96", "0")]
        said = checkup.report(STATS, streets=rows)
        self.assertIn("96% Gate Road 1,1 to 2,2", said)
        self.assertNotIn("1% Lane", said)

    def test_an_older_mod_that_tells_less_is_enough(self):
        self.assertIn("10,000 people", checkup.report(STATS))

    def test_the_figures_come_without_a_verdict(self):
        """In a modded city other figures are normal, so the same words must come out whether a figure looks good or bad."""
        words = lambda text: re.sub(r"[-\d.,]+", "", text)
        calm = STATS.replace("sewage 1100", "sewage 100").replace("water 900", "water 90").replace("crime 5", "crime 95").replace("deaths 30", "deaths 900")
        self.assertEqual(sorted(words(checkup.report(STATS)).splitlines()), sorted(words(checkup.report(calm)).splitlines()))

    def test_history_gives_both_extremes_and_today_per_head(self):
        told = checkup.read_history(history(EducatedCount=[4000, 6000, 8000, 10000], TrafficFlow=[90, 92, 85, 60], DeathRate=[4, 6, 8, 10]))
        rows = {name: (high, low, now) for name, high, _, low, _, now in checkup.then_and_now(told)}
        self.assertEqual(rows["traffic flow"], (92, 60, 60))
        self.assertEqual(rows["deaths per 1,000 people"], (1, 1, 1))

    def test_histories_that_end_on_other_days_are_still_compared(self):
        text = history(EducatedCount=[4000, 6000, 8000, 9000, 10000]) + "\nPrisonerAmount | 2020-01-01 | 2023-12-12 | 8 8 8 9 10"
        (name, *_, now), = checkup.then_and_now(checkup.read_history(text))
        self.assertEqual((name, now), ("prisoners per 1,000 people", 1))


if __name__ == "__main__":
    unittest.main()
