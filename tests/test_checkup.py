"""What the check-up must tell the player, on made-up cities."""
import datetime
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

    def test_services_the_city_does_not_have_are_not_limits(self):
        self.assertNotIn("heating", checkup.report(STATS.replace("heating 0 0", "heating 5 0"), extra=9000))

    def test_a_school_that_is_wanted_but_absent_is_named_and_so_is_crime(self):
        import re
        said = checkup.report(re.sub(r"crime \d+", "crime 21", STATS) + "\nhigh-school 181 0\nuniversity 0 0")
        self.assertIn("no high school yet, and 181 people", said)
        self.assertIn("crime is 21%", said)
        self.assertNotIn("no university", said)

    def test_power_is_judged_by_the_coldest_weather_and_not_by_todays(self):
        warm = STATS + "\ntemperature 24\ncoldest 1"
        self.assertIn("electricity: 65% used", checkup.report(warm))
        self.assertIn("today it is 24 and 50% is used", checkup.report(warm))
        for known in (STATS, STATS + "\ntemperature 1\ncoldest 1", warm.replace("heating 0 0", "heating 5 900")):
            self.assertIn("electricity: 50% used", checkup.report(known))

    def test_a_city_that_outgrew_its_schooling_is_told_so(self):
        told = lambda *n: checkup.report(STATS + "".join(f"\nworkers-{k} {c}" for k, c in zip(("uneducated", "educated", "well-educated", "highly-educated"), n)))
        self.assertIn("80% of those who can work never went to school", told(772, 136, 54, 0))
        self.assertNotIn("never went to school", told(300, 500, 100, 60))
        self.assertNotIn("never went to school", checkup.report(STATS), "an older mod does not know it")

    def test_growth_lists_only_what_would_be_short(self):
        limits, _ = checkup.read_stats(STATS)
        self.assertEqual(checkup.missing(limits, 10000, 12000), [("water", 80), ("sewage", 320)])

    def test_a_limit_that_is_passed_already_is_said_plainly(self):
        self.assertIn("sewage: 110% used, already short", checkup.report(STATS))

    def test_full_landfills_ageing_and_the_job_mismatch_are_named(self):
        said = checkup.report(STATS)
        for words in ("landfill space: 100% full", "30% are seniors", "80% of them highly educated", "most of them in industry",
                      "7 dead are waiting for a hearse, and the city has no cemetery"):
            self.assertIn(words, said)

    def test_a_slip_names_the_best_time_and_ignores_the_tiny_start(self):
        told = checkup.read_history(history(EducatedCount=[10, 4000, 6000, 8000, 9000, 10000], TrafficFlow=[100, 90, 92, 85, 80, 60]))
        (label, best, day, now), = checkup.slipped(told)
        self.assertEqual((label, best, now), ("traffic flow", 92, 60))
        self.assertLess(abs((day - datetime.date(2022, 1, 1)).days), 5)   # third of six stretches: half of the time

    def test_histories_that_end_on_other_days_are_still_compared(self):
        text = history(EducatedCount=[4000, 6000, 8000, 9000, 10000]) + "\nCityHappiness | 2020-01-01 | 2023-12-12 | 80 82 84 70 60"
        self.assertEqual([row[0] for row in checkup.slipped(checkup.read_history(text))], ["happiness"])

    def test_counts_are_compared_per_head_so_growth_alone_is_no_slip(self):
        told = checkup.read_history(history(EducatedCount=[4000, 6000, 8000, 10000], DeathRate=[4, 6, 8, 10]))
        self.assertEqual(checkup.slipped(told), [])

    def step(self, **changes):
        limits = {"water": (changes.pop("water", 500), 1000)}
        v = checkup.read_stats(STATS)[1]
        idle = changes.pop("idle", 0)
        v.update({"unemployed-" + k: 0 for k in ("uneducated", "educated", "well-educated")}, **{"unemployed-highly-educated": idle}, **changes)
        return checkup.next_step(limits, v)

    def test_services_come_before_people(self):
        self.assertTrue(self.step(water=890, jobs=9000).startswith("services first: water"))

    def test_waiting_jobs_ask_for_homes_for_just_enough_people(self):
        self.assertIn("homes for about 2,000 people", self.step(jobs=6000, employed=5000, idle=0))

    def test_a_step_never_outgrows_the_services(self):
        self.assertIn("homes for about 2,400 people", self.step(water=720, jobs=9000, employed=4000, idle=0))

    def test_a_full_jail_does_not_forbid_homes_but_is_named(self):
        v = checkup.read_stats(STATS)[1]
        v.update({"unemployed-" + k: 0 for k in ("uneducated", "educated", "well-educated", "highly-educated")}, jobs=6000, employed=5000)
        said = checkup.next_step({"water": (500, 1000), "jails": (101, 100)}, v)
        self.assertIn("homes for about 2,000 people", said)
        self.assertIn("Add jail places along with it", said)

    def test_rounding_never_goes_past_what_the_services_allow(self):
        self.assertIn("homes for about 250 people", self.step(water=878, jobs=9000, employed=4000, idle=0))

    def test_idle_people_ask_for_workplaces_first(self):
        self.assertIn("workplaces for about 1,000", self.step(jobs=5000, employed=4500, idle=1500))

    def test_a_balanced_city_grows_on_both_sides(self):
        self.assertTrue(self.step(jobs=5000, employed=4900, idle=100).startswith("both together: homes for about 500 people and about 250 jobs"))

    def test_no_history_is_not_reported_as_no_slip(self):
        self.assertNotIn("slipped", checkup.report(STATS))


if __name__ == "__main__":
    unittest.main()
