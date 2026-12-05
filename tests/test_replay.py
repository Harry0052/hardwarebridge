"""Contract tests against the pinned Intel Berkeley mote log."""

from datetime import timedelta
import json
from pathlib import Path
import unittest

from tools.lablog import ARCHIVE, clock_reversals, deci_celsius, load, stamp_datetime
from tools.replay import build_report, case_rows, longest_outside, replay

ROOT = Path(__file__).resolve().parents[1]


class LabReplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.log = load(ARCHIVE)
        cls.mote1_fixed = replay(case_rows(cls.log, "mote1"), "fixed")
        cls.mote1_late = replay(case_rows(cls.log, "mote1"), "late-fault")
        cls.mote50_fixed = replay(case_rows(cls.log, "mote50"), "fixed")
        cls.mote45_fixed = replay(case_rows(cls.log, "mote45"), "fixed")

    def test_archive_fingerprint(self):
        stats = self.log.stats
        self.assertEqual(ARCHIVE.stat().st_size, 34422518)
        self.assertEqual(stats.rows, 2313682)
        self.assertEqual(stats.blank, 0)
        self.assertEqual(stats.bad_width, 0)
        self.assertEqual(stats.empty_mote, 526)
        self.assertEqual(stats.mote_outside, 9866)
        self.assertEqual(stats.roster, 2303290)
        self.assertEqual(stats.empty_channel, 93879)
        self.assertEqual(stats.temperature_readings, 2302918)
        self.assertEqual(stats.temp_empty_roster, 372)
        self.assertEqual(stats.exact_122153, 370196)
        self.assertEqual(stats.exact_122134, 2399)
        self.assertEqual(stats.top_temperature_tokens, (("122.153", 370196), ("21.8112", 16045)))
        self.assertEqual(stats.nonroster_122153, 0)
        self.assertEqual(stats.pair_122153_humidity, 204010)
        self.assertEqual(stats.motes_with_exact, 51)
        self.assertEqual(sorted(mote for mote, slot in self.log.motes.items() if slot.exact_122153 == 0), [5, 45, 50])
        self.assertEqual(sum(slot.n for slot in self.log.motes.values()), 2303290)
        self.assertEqual(sum(slot.exact_122153 for slot in self.log.motes.values()), 370196)
        self.assertEqual(self.log.motes[5].n, 35)
        self.assertEqual(self.log.motes[5].temp_empty, 35)
        self.assertEqual(stats.stamp_min, "2004-02-28 00:58:15.315133")
        self.assertEqual(stats.stamp_max, "2004-04-05 11:02:32.715337")
        self.assertEqual(stats.humidity_below_0, 295183)
        self.assertEqual(stats.humidity_above_100, 3901)
        self.assertEqual(stats.voltage_below_2, 2110)
        self.assertEqual(stats.voltage_above_3, 636)

    def test_opening_pair_and_clock(self):
        first, second = self.log.traces[1][:2]
        self.assertEqual((first.epoch, first.stamp, first.temperature, first.humidity, first.voltage),
                         (2, "2004-03-31 03:38:15.757551", "122.153", "-3.91901", "2.03397"))
        self.assertEqual((second.epoch, second.stamp, second.temperature),
                         (3, "2004-02-28 00:59:16.02785", "19.9884"))
        delta = stamp_datetime(first.stamp) - stamp_datetime(second.stamp)
        self.assertEqual(delta, timedelta(days=32, seconds=9539, microseconds=729701))
        self.assertEqual(clock_reversals(self.log.traces[1]), 3472)
        self.assertEqual(len(self.log.traces[1]) - 1, 43046)

    def test_mote50_stays_inside_the_window(self):
        from decimal import Decimal
        temps = [Decimal(sample.temperature) for sample in self.log.traces[50]]
        self.assertEqual(min(temps), Decimal("13.9124"))
        self.assertEqual(max(temps), Decimal("30.9448"))
        self.assertEqual(len(self.mote50_fixed["observations"]), 15741)
        self.assertIsNone(self.mote50_fixed["first_violation_ms"])
        self.assertEqual(self.mote50_fixed["degraded_polls"], 0)

    def test_mote1_fixed_matches_contract_and_late_build_diverges(self):
        self.assertEqual(len(self.mote1_fixed["observations"]), 43047)
        self.assertIsNone(self.mote1_fixed["first_violation_ms"])
        self.assertEqual(self.mote1_fixed["degraded_polls"], 3648)
        opening = self.mote1_fixed["observations"]
        self.assertEqual(opening[0]["status"], 3)
        self.assertFalse(opening[0]["accepted"])
        self.assertFalse(opening[0]["degraded"])
        self.assertEqual(opening[0]["temperature_c"], "122.153")
        self.assertEqual(deci_celsius("122.153"), 1222)
        self.assertEqual(opening[1]["status"], 0)
        self.assertTrue(opening[1]["accepted"])
        self.assertEqual(opening[1]["temperature_c"], "19.9884")
        self.assertEqual(self.mote1_late["first_violation_ms"], 23098000)
        violation = self.mote1_late["observations"][23097]
        self.assertEqual(violation["tick_ms"], 23098000)
        self.assertEqual(violation["temperature_c"], "60.1292")
        self.assertEqual(violation["epoch"], 34027)
        self.assertEqual(violation["logged_at"], "2004-03-23 12:29:31.030215")
        self.assertTrue(violation["expected_degraded"])
        self.assertFalse(violation["degraded"])
        previous = self.mote1_late["observations"][23095:23097]
        self.assertEqual([row["temperature_c"] for row in previous], ["60.5016", "60.1586"])
        self.assertEqual([row["epoch"] for row in previous], [34024, 34025])

    def test_longest_122153_run(self):
        run = longest_outside(self.log.traces[1])
        self.assertEqual(run["samples"], 1079)
        self.assertEqual(run["token"], "122.153")
        self.assertEqual(run["epoch_first"], 47860)
        self.assertEqual(run["epoch_last"], 50138)
        self.assertEqual(run["missing_epochs"], 1200)
        self.assertEqual(run["stamp_first"], "2004-03-28 07:46:12.588012")
        self.assertEqual(run["stamp_last"], "2004-03-29 02:45:16.928225")
        self.assertEqual(
            stamp_datetime(run["stamp_last"]) - stamp_datetime(run["stamp_first"]),
            timedelta(hours=18, minutes=59, seconds=4, microseconds=340213),
        )

    def test_mote45_never_reaches_three_strikes(self):
        self.assertEqual(self.mote45_fixed["degraded_polls"], 0)
        self.assertIsNone(self.mote45_fixed["first_violation_ms"])
        outside = sum(1 for row in self.mote45_fixed["observations"] if row["status"] != 0)
        self.assertEqual(outside, 20)
        self.assertEqual(longest_outside(self.log.traces[45])["samples"], 1)

    def test_seeded_callbacks_on_real_mote50_prefix(self):
        for kind in ("missing", "stale", "range"):
            with self.subTest(kind=kind):
                rows = case_rows(self.log, kind)
                self.assertTrue(all(row["fixture"] for row in rows[:3]))
                self.assertEqual(replay(rows, "late-fault")["first_violation_ms"], 3000)
                fixed = replay(rows, "fixed")
                self.assertIsNone(fixed["first_violation_ms"])
                self.assertEqual([row["degraded"] for row in fixed["observations"][:5]], [False, False, True, True, False])
                self.assertEqual(replay(rows, "fixed"), fixed)
        if kind == "range":
            pass
        ranged = case_rows(self.log, "range")
        self.assertEqual(ranged[0]["temperature_c"], "122.153")
        self.assertEqual(ranged[0]["logged_temperature_c"], "16.676")
        isolated = replay(case_rows(self.log, "isolated"), "fixed")
        self.assertIsNone(isolated["first_violation_ms"])
        self.assertTrue(all(not row["degraded"] for row in isolated["observations"]))

    def test_reject_unknown_oversized_and_non_monotone(self):
        rows = case_rows(self.log, "stale")
        with self.assertRaises(ValueError):
            case_rows(self.log, "bad")
        with self.assertRaises(ValueError):
            replay(rows, "bad")
        broken = json.loads(json.dumps(rows))
        broken[1]["tick_ms"] = 1000
        with self.assertRaises(ValueError):
            replay(broken, "fixed")
        broken = json.loads(json.dumps(rows))
        broken[1]["deci_c"] = 999999
        with self.assertRaises(ValueError):
            replay(broken, "fixed")

    def test_report_and_page_quote_the_same_counts(self):
        report = build_report(self.log)
        self.assertEqual(report["exact_122153"], 370196)
        self.assertEqual(report["cases"]["mote1-fixed"]["degraded_polls"], 3648)
        self.assertEqual(report["cases"]["mote1-late-fault"]["first_violation_ms"], 23098000)
        self.assertEqual(report["mote1_reversals"], 3472)
        self.assertEqual(report["mote50_span"], {"rows": 15741, "min_c": "13.9124", "max_c": "30.9448"})
        self.assertEqual(f"{report['exact_122153'] / report['temperature_readings'] * 100:.3f}%", "16.075%")
        page = (ROOT / "web" / "index.html").read_text()
        self.assertIn("16.075%", page)
        self.assertIn("21.8112", page)
        self.assertIn("16,045", page)
        script = (ROOT / "web" / "app.mjs").read_text()
        for fragment in ("370,196", "2,302,918", "204,010", "122.153", "-3.91901", "3,472", "3,648", "43,047", "15,741", "1,079"):
            self.assertIn(fragment, page)
        self.assertNotIn("beijing", page.lower())
        self.assertNotIn("Aotizhongxin", page)
        self.assertIn('fetch("./reports.json"', script)
        self.assertNotIn("beijing", script.lower())
        self.assertTrue(all(not line.strip().startswith(("fetch('/", 'fetch("/')) for line in script.splitlines()))


if __name__ == "__main__":
    unittest.main()
