"""Reconcile the budget-paid intelligence and catalogue tests using case arithmetic."""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_output(name):
    return json.loads((ROOT / "outputs" / name).read_text())


class FinalReviewTests(unittest.TestCase):
    def setUp(self):
        self.analysis = read_output("analysis.json")
        self.fees = read_output("intelligence_budget.json")

    def test_fee_branch_ledgers(self):
        with (ROOT / "data/regions.csv").open() as stream:
            exposure = {row["cell"]: float(row["value_m"])
                        * float(row["damage_probability_if_war"] or 0) / 1000
                        for row in csv.DictReader(stream)}
        for experiment in self.fees["results"]:
            accuracy = experiment["accuracy"]
            for record in [experiment["at_ceiling"], experiment["next_grid"]]:
                if record is None:
                    continue
                branch_costs = []
                for multiplier, branch in zip((1.5-accuracy, .5+accuracy), record["branches"]):
                    cash, damage = [0.] * 5, [sum(exposure.values())] * 5
                    plan = branch["plan"]
                    self.assertIsNone(plan["pass_start"])
                    self.assertFalse(any(plan["diplomacy"]))
                    self.assertEqual(len(plan["sites"]), len({s["cell"] for s in plan["sites"]}))
                    for site in plan["sites"]:
                        start = site["year"]
                        if site["mode"] == "cash":
                            cash[start] += .300
                        for year in range(start, 5):
                            if site["mode"] == "terms":
                                cash[year] += .330 / (5-start)
                            damage[year] -= exposure[site["cell"]] / 2
                    for year, payment in enumerate(cash):
                        self.assertAlmostEqual(payment, branch["cash"][year])
                        self.assertLessEqual(payment + (record["fee"] if year == 0 else 0), 1.5+1e-8)
                    total = sum(cash) + sum(d * multiplier * p["linear"]
                                             for d,p in zip(damage,self.analysis["forecast"]))
                    self.assertAlmostEqual(total, branch["total"])
                    branch_costs.append(total)
                self.assertAlmostEqual(self.fees["no_report_cost"] - record["fee"]
                                       - sum(branch_costs)/2, record["net_gain"])

    def test_fee_ceiling_certificate(self):
        medium, strong, perfect = self.fees["results"]
        self.assertAlmostEqual(medium["ceiling"], 0)
        self.assertAlmostEqual(strong["ceiling"], .0233090089965)
        self.assertAlmostEqual(perfect["gross"], .20527652633527)
        self.assertAlmostEqual(perfect["ceiling"], .114)
        self.assertGreater(perfect["at_ceiling"]["net_gain"], 0)
        after = perfect["next_grid"]
        self.assertAlmostEqual(after["fee"] - perfect["ceiling"], self.fees["grid"])
        self.assertLess(self.fees["no_report_cost"] - after["portfolio_cost"] - perfect["ceiling"], 0)
        self.assertEqual(perfect["at_ceiling"]["branches"][1]["new_sites"], [21, 1, 0, 0, 0])

    def test_catalogue_threshold_against_every_switch(self):
        rows = read_output("catalogue_screen.json")["thresholds"]
        lines = self.analysis["envelope"]
        switches = sorted({.5, 1., 1.5} | {s["low"] for s in lines if .5 < s["low"] < 1.5})
        for row in rows:
            spend = row["spend"]
            limits = [(min(s["spend"] + k*s["slope"] for s in lines) - spend)/k for k in switches]
            self.assertAlmostEqual(row["central_loss_limit_entire_band"], min(limits))
            self.assertAlmostEqual(row["residual_limit"], limits[switches.index(1.)])
            self.assertEqual(switches[limits.index(min(limits))], row["binding_multiplier"])

    def test_like_for_like_savings(self):
        info = read_output("information.json")
        central = self.analysis["plans"]["Central"]
        half_best = self.analysis["benchmarks"]["Half"]
        fixed_half = central["spend"] + .5*central["damage"]
        self.assertAlmostEqual((info["low_rank_control"]["total"] - half_best)*1000, 120)
        self.assertAlmostEqual((fixed_half-half_best)*1000, 410.553052671, places=5)
        self.assertAlmostEqual(central["total"]-fixed_half, 23.633614515, places=7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
