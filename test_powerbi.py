"""Cross-check Power BI source definitions and expected results without Desktop."""
import csv
import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
BI = ROOT / "powerbi"


class PowerBIReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "data/day.csv").open(encoding="utf-8-sig", newline="") as f:
            cls.rows = list(csv.DictReader(f))
        model = (BI / "BikeMaintenance.SemanticModel/model.bim").read_text(encoding="utf-8")
        cls.table = next(t for t in json.loads(model)["model"]["tables"] if t["name"] == "RentalDays")
        cls.query = "\n".join(cls.table["partitions"][0]["source"]["expression"])
        cls.measures = {m["name"]: m["expression"] for m in cls.table["measures"]}

    def test_exported_definitions_match_the_semantic_model(self):
        self.assertEqual(self.query.strip(), (BI / "RentalDays.m").read_text().strip())
        dax = "\n\n".join(f"{name} = {expr}" for name, expr in self.measures.items())
        self.assertEqual(dax, (BI / "Measures.dax").read_text().strip())

    def test_calendar_labels_and_order(self):
        labels = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        self.assertIn("{" + ",".join(json.dumps(day) for day in labels) + "}{[WeekdayCode]}", self.query)
        weekday = next(c for c in self.table["columns"] if c["name"] == "Weekday")
        self.assertEqual(weekday["sortByColumn"], "WeekdayCode")
        for row in self.rows:
            day = date.fromisoformat(row["dteday"])
            self.assertEqual(int(row["weekday"]), day.isoweekday() % 7)
            self.assertEqual(int(row["mnth"]), day.month)

    def test_slicer_reference_values(self):
        # The 25th percentile is the 92nd observation in the sorted 365-day training year.
        training = sorted(int(r["cnt"]) for r in self.rows if r["dteday"].startswith("2011-"))
        self.assertEqual(len(training), 365)
        cutoff = training[91]
        self.assertEqual(float(self.measures["Training low-demand threshold"]), cutoff)
        self.assertIn(f"[Rentals] <= {float(cutoff)}", self.query)
        cases = [
            ({}, (731, 3292679, 4504.3, 108)),
            ({"yr": "1"}, (366, 2049576, 5599.9, 16)),
            ({"yr": "1", "mnth": "1"}, (31, 96744, 3120.8, 3)),
            ({"yr": "1", "mnth": "1", "workingday": "1"}, (20, 66907, 3345.4, 0)),
            ({"yr": "1", "mnth": "1", "workingday": "1", "weathersit": "1"},
             (11, 39828, 3620.7, 0)),
            ({"weekday": "0"}, (105, 444027, 4228.8, 16)),
        ]
        for filters, expected in cases:
            with self.subTest(filters=filters):
                counts = [int(row["cnt"]) for row in self.rows
                          if all(row[k] == v for k, v in filters.items())]
                self.assertEqual(len(counts), expected[0])
                self.assertEqual(sum(counts), expected[1])
                mean = Decimal(sum(counts)) / len(counts)
                rounded = mean.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
                self.assertEqual(rounded, Decimal(str(expected[2])))
                self.assertEqual(sum(value <= cutoff for value in counts), expected[3])


if __name__ == "__main__":
    unittest.main()
