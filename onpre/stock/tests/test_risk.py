import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from risk import evaluate

H = lambda name, value, cost=None, bucket="core": {"name": name, "value": value, "cost": cost or value, "bucket": bucket}


def levels(alerts):
    return {a.rule: a.level for a in alerts}


class RiskTest(unittest.TestCase):
    def test_ok(self):
        a = evaluate(1_000_000, 1_000_000, 1_000_000, [H("A", 400_000), H("B", 400_000)])
        self.assertEqual(levels(a), {"ok": "INFO"})

    def test_drawdown_warn_and_halt(self):
        self.assertEqual(levels(evaluate(890_000, 1_000_000, 1_000_000, [H("A", 400_000)]))["drawdown"], "WARN")
        self.assertEqual(levels(evaluate(790_000, 1_000_000, 1_000_000, [H("A", 400_000)]))["drawdown"], "HALT")

    def test_total_loss(self):
        self.assertIn("total_loss", levels(evaluate(890_000, 1_000_000, 890_000, [H("A", 400_000)])))

    def test_concentration(self):
        self.assertIn("concentration", levels(evaluate(1_000_000, 1_000_000, 1_000_000, [H("A", 700_000)])))

    def test_satellite_halt(self):
        a = evaluate(980_000, 1_000_000, 1_000_000, [H("S", 160_000, 200_000, "satellite")])
        self.assertEqual(levels(a)["satellite"], "HALT")

    def test_stale(self):
        self.assertIn("stale_data", levels(evaluate(1_000_000, 1_000_000, 1_000_000, [H("A", 100_000)], stale_days=6)))

    def test_peak_below_value_no_false_alarm(self):
        self.assertEqual(levels(evaluate(1_100_000, 1_000_000, 1_000_000, [H("A", 400_000)])), {"ok": "INFO"})

    def test_invalid(self):
        self.assertEqual(levels(evaluate(0, 1_000_000, 1_000_000, []))["invalid"], "HALT")


if __name__ == "__main__":
    unittest.main()
