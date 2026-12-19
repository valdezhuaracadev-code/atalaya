import importlib.util
import unittest


SCRIPT = __file__.replace("test_normalize_noaa_windows.py", "../normalize_noaa_windows.py")
SPEC = importlib.util.spec_from_file_location("normalize_noaa_windows", SCRIPT)


class NormalizeNoaaWindowsTests(unittest.TestCase):
    def test_windows_script_imports(self):
        try:
            import rio_cogeo  # noqa: F401
        except ImportError:
            self.skipTest("rio-cogeo no está instalado en este intérprete")
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        self.assertEqual([("24h", 1), ("72h", 3), ("10d", 10)], list(module.WINDOWS))


if __name__ == "__main__":
    unittest.main()
