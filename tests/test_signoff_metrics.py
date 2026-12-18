"""Verification tests for Cadence Genus and Innovus 45nm physical sign-off metrics."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.signoff_audit import load_signoff_metrics, verify_signoff_closure


class TestPhysicalSignoffMetrics(unittest.TestCase):
    def test_signoff_csv_closure(self):
        rows = load_signoff_metrics(ROOT / "results" / "signoff_metrics.csv")
        summary = verify_signoff_closure(rows)
        self.assertAlmostEqual(summary["setup_wns_ns"], 4.748, places=3)
        self.assertAlmostEqual(summary["hold_wns_ns"], 0.040, places=3)
        self.assertAlmostEqual(summary["core_density_pct"], 58.111, places=3)
        self.assertEqual(summary["connectivity_violations"], 0)


if __name__ == "__main__":
    unittest.main()
