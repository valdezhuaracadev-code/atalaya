import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "sources_noaa_chirps.py"
SPEC = importlib.util.spec_from_file_location("sources_noaa_chirps", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class SourcesTests(unittest.TestCase):
    @patch.object(mod, "fetch", return_value=(b"longitude,latitude,time,sst\n", "text/csv"))
    def test_noaa_probe_marks_minimal_public_data(self, _fetch):
        result = mod.noaa_probe()
        self.assertEqual(result["source"], "NOAA OISST")
        self.assertEqual(result["status"], "probe_ok")

    @patch.object(mod, "fetch", return_value=(b"<html>Index of /global_daily/</html>", "text/html"))
    def test_chirps_probe_recognizes_catalog(self, _fetch):
        result = mod.chirps_probe()
        self.assertEqual(result["source"], "CHIRPS")
        self.assertEqual(result["status"], "catalog_ok")

    def test_write_report_creates_parent_and_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "probe.csv"
            mod.write_report(output, [{
                "source": "NOAA OISST",
                "status": "probe_ok",
                "url": "https://example.invalid",
                "content_type": "text/csv",
                "sha256": "abc",
                "bytes": "1",
            }])
            self.assertTrue(output.is_file())

    def test_persist_raw_writes_bytes_and_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = mod.persist_raw(
                "noaa-oisst",
                "https://example.invalid",
                b"sst,time\n1,2025",
                "text/csv",
                Path(directory),
            )
            self.assertTrue(Path(manifest["raw_path"]).is_file())
            self.assertEqual(manifest["bytes"], 15)


if __name__ == "__main__":
    unittest.main()
