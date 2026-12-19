import importlib.util
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "normalize_noaa_cog.py"
SPEC = importlib.util.spec_from_file_location("normalize_noaa_cog", SCRIPT)


class NormalizeNoaaCogTests(unittest.TestCase):
    def test_script_imports_raster_dependencies(self):
        try:
            import rio_cogeo  # noqa: F401
        except ImportError:
            self.skipTest("rio-cogeo no está instalado en este intérprete")
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        self.assertTrue(callable(module.make_geotiff))
        self.assertTrue(callable(module.translate_cog))


if __name__ == "__main__":
    unittest.main()
