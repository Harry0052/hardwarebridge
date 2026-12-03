import copy
import json
from pathlib import Path
import unittest
from tools.replay import replay, scenario

REFERENCE=json.loads(Path("data/temperature.json").read_text())


class ContractTest(unittest.TestCase):
    def test_healthy_published_temperature_stays_in_order(self):
        rows=scenario(REFERENCE,"recorded")
        result=replay(rows,"fixed")
        self.assertEqual(len(rows),4096)
        self.assertIsNone(result["first_violation_ms"])
        self.assertEqual([r["source_hour"] for r in result["observations"]],[r[0] for r in REFERENCE["rows"]])

    def test_fault_and_recovery(self):
        for kind in ("missing","stale","range"):
            with self.subTest(kind=kind):
                rows=scenario(REFERENCE,kind)
                self.assertEqual(replay(rows,"late-fault")["first_violation_ms"],3000)
                fixed=replay(rows,"fixed")
                self.assertIsNone(fixed["first_violation_ms"])
                self.assertEqual([x["degraded"] for x in fixed["observations"][:5]],[False,False,True,True,False])
                self.assertEqual(replay(rows,"fixed"),fixed)

    def test_isolated_loss(self):
        result=replay(scenario(REFERENCE,"isolated"),"fixed")
        self.assertIsNone(result["first_violation_ms"])
        self.assertTrue(all(not x["degraded"] for x in result["observations"]))

    def test_reject_unknown_oversized_and_non_monotone(self):
        rows=scenario(REFERENCE,"stale")
        with self.assertRaises(ValueError): scenario(REFERENCE,"bad")
        with self.assertRaises(ValueError): replay(rows,"bad")
        broken=copy.deepcopy(rows); broken[1]["tick_ms"]=1000
        with self.assertRaises(ValueError): replay(broken,"fixed")
        broken=copy.deepcopy(rows); broken[1]["temperature"]=999999
        with self.assertRaises(ValueError): replay(broken,"fixed")
