import importlib.util
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "normalize_official_sources.py"
SPEC = importlib.util.spec_from_file_location("normalize_official_sources", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class NormalizeOfficialSourcesTests(unittest.TestCase):
    def test_sigrid_row_pattern(self):
        line = "1    AMAZONAS        CHACHAPOYAS         CHACHAPOYAS                       010101             Muy Bajo       Oficio N 1"
        match = mod.ROW_PATTERN.match(line)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(3), "010101")
        self.assertEqual(match.group(4), "Muy Bajo")


if __name__ == "__main__":
    unittest.main()
