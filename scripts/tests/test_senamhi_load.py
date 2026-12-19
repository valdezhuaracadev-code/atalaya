import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class SenamhiLoadTests(unittest.TestCase):
    def test_migration_creates_warning_table_indexes(self):
        sql = (ROOT / "db" / "migrations" / "004_senamhi_weather_active.sql").read_text(
            encoding="utf-8"
        )
        self.assertIn("sigrid.aviso_senamhi", sql)
        self.assertIn("aviso_senamhi_geom_gist", sql)
        self.assertIn("geometry(Polygon, 4326)", sql)


if __name__ == "__main__":
    unittest.main()
