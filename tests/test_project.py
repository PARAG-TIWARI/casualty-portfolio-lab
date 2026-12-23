import json
import sqlite3
import unittest

import pandas as pd

from src.pipeline import ROOT, backtest, build, load, project, validate


class PortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = load()
        with sqlite3.connect(":memory:") as db:
            cls.book, cls.t, cls.f = build(cls.d, db)

    def test_complete_panel(self):
        self.assertEqual((len(self.d), len(self.t), len(self.book)), (71650, 600, 60))
        self.assertEqual(self.d.GRCODE.nunique(), 374)
        self.assertEqual(self.book.premium.sum(), 292347082)
        self.assertEqual(self.book.actual.sum(), 201805628)
        self.assertEqual(self.book.forecast.sum(), 200146798)
        self.assertEqual(self.book.query("year==1998").gap.abs().sum(), 0)

    def test_missing_and_duplicate(self):
        for d in [self.d.iloc[1:], pd.concat([self.d, self.d.head(1)])]:
            with self.assertRaises(ValueError):
                validate(d)

    def test_cutoff_no_leakage(self):
        changed = self.d.copy()
        changed.loc[changed.DevelopmentYear > 2007, "CumPaidLoss"] += 100
        with sqlite3.connect(":memory:") as db:
            result, _, f = build(changed, db)
        pd.testing.assert_frame_equal(f, self.f)
        pd.testing.assert_series_equal(self.book.forecast, result.forecast)
        self.assertNotEqual(result.actual.sum(), self.book.actual.sum())

    def test_link_pairs(self):
        self.assertTrue(self.f.pairs.eq(10 - self.f.age).all())
        self.assertTrue(self.f.factor.gt(0).all())
        with self.assertRaises(ValueError):
            project(self.t, self.f.iloc[1:])

    def test_scores(self):
        result = backtest(self.t)
        self.assertEqual(len(result), 270)
        self.assertEqual(
            result.groupby("valuation").size().tolist(), list(range(54, 0, -6))
        )
        for method, value in [("ladder", 0.08929), ("forest", 0.20518)]:
            self.assertAlmostEqual(
                (result[method] - result.actual).abs().sum()
                / result.actual.abs().sum(),
                value,
                places=4,
            )

    def test_powerbi_bindings(self):
        path = ROOT / "powerbi"
        files = {
            f: json.loads(f.read_text())
            for f in path.rglob("*")
            if f.suffix in {".json", ".pbip", ".pbir", ".pbism", ".bim"}
        }
        table = files[path / "Casualty.SemanticModel/model.bim"]["model"]["tables"][0]
        names = {f["name"] for f in table["columns"] + table["measures"]}
        visuals = [v["visual"] for f, v in files.items() if f.name == "visual.json"]
        self.assertEqual(len(visuals), 9)
        for visual in visuals:
            for role in visual["query"]["queryState"].values():
                for projection in role["projections"]:
                    self.assertIn(projection["queryRef"].split(".")[1], names)
