import importlib.util
import tempfile
import unittest
import csv
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "normalize_senamhi_warnings.py"
SPEC = importlib.util.spec_from_file_location("normalize_senamhi_warnings", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class NormalizeSenamhiWarningsTests(unittest.TestCase):
    def test_normalize_and_write(self):
        payload = b'{"status":true,"data":[{"id":1,"number":2,"bbox":[-81,-18,-68,-3]}]}'
        rows = mod.normalize(payload)
        self.assertEqual(len(rows), 1)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "warnings.csv"
            mod.write_csv(rows, output)
            with output.open(newline="", encoding="utf-8") as stream:
                written = list(csv.DictReader(stream))
        self.assertEqual(written[0]["id"], "1")
        self.assertIn("-81", written[0]["bbox"])


if __name__ == "__main__":
    unittest.main()
