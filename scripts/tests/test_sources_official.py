import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "sources_official.py"
SPEC = importlib.util.spec_from_file_location("sources_official", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class OfficialSourcesTests(unittest.TestCase):
    @patch.object(mod, "fetch", return_value=(b'{"status":true,"data":[]}', "application/json"))
    def test_run_probes_senamhi_api(self, _fetch):
        with tempfile.TemporaryDirectory() as directory:
            rows = mod.run(Path(directory))
        senamhi = next(row for row in rows if row["source"] == "senamhi-events")
        self.assertEqual(senamhi["status"], "probe_ok")
        self.assertEqual(senamhi["kind"], "api_json")
        self.assertIn("senamhi-weather-active", [row["source"] for row in rows])

    def test_persist_writes_raw_and_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = mod.persist("senamhi-events", "https://example.invalid", b"data", "text/plain", Path(directory))
            self.assertTrue(Path(manifest["raw_path"]).is_file())


if __name__ == "__main__":
    unittest.main()
