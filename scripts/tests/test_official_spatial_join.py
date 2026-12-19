import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class OfficialSpatialJoinTests(unittest.TestCase):
    def test_migrations_create_geometry_and_join_tables(self):
        district = (ROOT / "db" / "migrations" / "005_inei_district_geometry.sql").read_text(
            encoding="utf-8"
        )
        join = (ROOT / "db" / "migrations" / "006_sigrid_senamhi_district_join.sql").read_text(
            encoding="utf-8"
        )
        self.assertIn("distrito_geometria", district)
        self.assertIn("geometry(MultiPolygon, 4326)", district)
        self.assertIn("distrito_aviso_senamhi", join)
        self.assertIn("PRIMARY KEY (ubigeo, senamhi_aviso_id)", join)


if __name__ == "__main__":
    unittest.main()
