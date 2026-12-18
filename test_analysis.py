import importlib.util
from pathlib import Path
import tempfile
import unittest
import pandas as pd

spec = importlib.util.spec_from_file_location(
    "bike_analysis", Path(__file__).with_name("analysis.py")
)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class BikeTests(unittest.TestCase):
    def test_source_bytes_match_the_manifest_and_published_evidence(self):
        import hashlib
        import json

        root = Path(__file__).parent
        digest = hashlib.sha256((root / "data/day.csv").read_bytes()).hexdigest()
        manifest = json.loads((root / "data/manifest.json").read_text())
        evidence = json.loads((root / "results/evidence.json").read_text())
        self.assertEqual(digest, manifest["sha256"])
        self.assertEqual(digest, evidence["source"]["sha256"])

    def test_forecast_excludes_target_components(self):
        train = pd.DataFrame(
            {
                "weekday": [1, 1, 2],
                "mnth": [1, 2, 1],
                "cnt": [10, 20, 30],
                "casual": [5, 10, 15],
                "registered": [5, 10, 15],
            }
        )
        test = pd.DataFrame(
            {
                "weekday": [1, 2],
                "mnth": [1, 2],
                "cnt": [999, 999],
                "casual": [999, 999],
                "registered": [999, 999],
            }
        )
        result = b.calendar_predict(train, test)
        test[["cnt", "casual", "registered"]] = 0
        self.assertEqual(result.tolist(), b.calendar_predict(train, test).tolist())
        self.assertEqual(result.tolist(), [10, 30])

    def test_source_reconciles_and_dates_are_unique(self):
        frame = b.read_data(Path(__file__).parent / "data/day.csv")
        self.assertEqual(len(frame), 731)
        self.assertEqual(int(frame.cnt.sum()), 3292679)

    def test_duplicate_dates_are_rejected(self):
        frame = pd.read_csv(Path(__file__).parent / "data/day.csv")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.csv"
            pd.concat([frame, frame.iloc[:1]]).to_csv(p, index=False)
            with self.assertRaisesRegex(ValueError, "once"):
                b.read_data(p)


if __name__ == "__main__":
    unittest.main()


class RentalFindings(unittest.TestCase):
    def test_weekday_and_weekend_means(self):
        d = b.read_data(Path(__file__).parent / "data/day.csv")
        self.assertAlmostEqual(
            d.loc[d.weekday.between(1, 5), "cnt"].mean(), 4550.57, places=2
        )
        self.assertAlmostEqual(
            d.loc[d.weekday.isin([0, 6]), "cnt"].mean(), 4389.69, places=2
        )

    def test_hourly_observations(self):
        import json

        records = json.loads((Path(__file__).parent / "hourly.json").read_text())
        self.assertEqual(len(records), 168)
        self.assertEqual(sum(r[2] for r in records), 17379)
