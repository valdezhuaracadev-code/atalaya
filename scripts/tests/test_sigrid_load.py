import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class SigridLoadTests(unittest.TestCase):
    def test_migration_creates_risk_table_and_indexes(self):
        sql = (ROOT / "db" / "migrations" / "003_sigrid_fondes_district_risk.sql").read_text(
            encoding="utf-8"
        )
        self.assertIn("sigrid.fondes_district_risk", sql)
        self.assertIn("ubigeo char(6) PRIMARY KEY", sql)
        self.assertIn("fondes_district_risk_level_idx", sql)


if __name__ == "__main__":
    unittest.main()
