import importlib.util
import unittest


SCRIPT = __file__.replace("test_chirps_climateserv_windows.py", "../chirps_climateserv_windows.py")
SPEC = importlib.util.spec_from_file_location("chirps_climateserv_windows", SCRIPT)


class ChirpsClimateServWindowsTests(unittest.TestCase):
    def test_script_imports_and_has_geometry(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        self.assertEqual(module.GEOMETRY["type"], "Polygon")
        self.assertIn("climateserv.servirglobal.net", module.BASE)


if __name__ == "__main__":
    unittest.main()
