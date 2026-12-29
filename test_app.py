import json
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from analytics import clean, demo, analyze, benchmark, segments
from audit import impact
from app import app


class TestPlanner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = demo()
        cls.plan = analyze(cls.raw)

    def test_amount(self):
        with self.assertRaises(ValueError):
            clean(self.raw.assign(Amount=-1))
        with self.assertRaises(ValueError):
            clean(self.raw.assign(Price=1000))

    def test_duplicate_policy(self):
        pair = pd.concat([self.raw.head(1)] * 2)
        self.assertEqual(len(clean(pair)), 2)
        self.assertEqual(len(clean(pair.assign(LineID="same"))), 1)
        with self.assertRaises(ValueError):
            clean(self.raw.assign(LineID="same"))

    def test_missing_and_units(self):
        d = self.raw.copy()
        d.loc[0, "Unit"] = "Crate"
        a = analyze(d[d.Date != d.Date.iloc[100]])
        self.assertEqual(len(a["missing"]), 1)
        self.assertEqual(len(a["plans"]), a["products"] + 1)
        self.assertIn(None, a["daily"])

    def test_segments(self):
        self.assertIsNone(segments(self.raw.drop(columns="Customer")))
        self.assertEqual(sum(g["sales"] for g in self.plan["customers"]), self.plan["sales"])
        self.assertEqual(sum(g["buyers"] for g in self.plan["customers"]), 80)

    def test_holdout_isolation(self):
        y = np.arange(60, dtype=float)
        a = benchmark(y, 3, 90)
        y[-14:] *= 500
        b = benchmark(y, 3, 90)
        for k in ("buffer", "model"):
            self.assertEqual(a[k], b[k])
        self.assertNotEqual(a["scores"][0]["mae"], b["scores"][0]["mae"])

    def test_constant(self):
        for lead in (1, 2, 3):
            result = benchmark(np.ones(60)*10, lead, 90)
            self.assertEqual(result["reorder"], 10*lead)
            self.assertEqual(result["buffer"], 0)
        self.assertIsNone(benchmark(np.zeros(60), 2, 90)["scores"][0]["wape"])

    def test_inventory(self):
        y = np.random.default_rng(5).poisson(5, 80)
        self.assertGreaterEqual(benchmark(y, 2, 95)["buffer"], benchmark(y, 2, 60)["buffer"])

    def test_impact(self):
        records = pd.DataFrame(dict(Period=["before", "after"], Stockouts=[5, 2],
                                    Orders=[100, 100], Waste=[12, 10], Produced=[200, 200]))
        self.assertAlmostEqual(impact(records)["Stockouts"]["change_pp"], -3)
        with self.assertRaises(ValueError):
            impact(records.assign(Orders=0))

    def test_report(self):
        a = json.loads(Path("web/verified.json").read_text())
        self.assertAlmostEqual(sum(x["revenue"] for x in a["groups"].values()), a["sales"])
        self.assertEqual(a["products"], sum(x["products"] for x in a["groups"].values()))
        self.assertAlmostEqual(a["groups"]["A"]["revenue"]/a["sales"]*100, a["top3"], places=3)

    def test_api(self):
        client = TestClient(app)
        for url in ("/", "/health", "/verified.json", "/api/plan?lead=1&service=95"):
            self.assertEqual(client.get(url).status_code, 200)
        self.assertEqual(client.get("/api/plan?lead=4").status_code, 422)
        self.assertEqual(client.get("/api/plan?service=100").status_code, 422)


if __name__ == "__main__":
    unittest.main()
