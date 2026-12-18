import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "validar_endpoints.py"
SPEC = importlib.util.spec_from_file_location("validar_endpoints", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class ValidarEndpointsTests(unittest.TestCase):
    def test_empty_url_is_pending_without_network(self):
        with patch.object(mod, "urlopen") as urlopen:
            result = mod.validate("   ")
        self.assertEqual(result["estado"], "pendiente_configuracion")
        urlopen.assert_not_called()

    def test_load_csv_utf8_bom_whitespace_and_sorted_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fuentes.csv"
            path.write_text(
                "\ufeff fuente , tipo , url , metodo , licencia\n"
                "Zeta,,https://z.example,,\n"
                "Alpha,oficial,,,lic\n"
                "\n",
                encoding="utf-8",
            )
            rows = mod.load_sources(path)
        self.assertEqual([row["fuente"] for row in rows], ["Alpha", "Zeta"])
        self.assertEqual(rows[0]["url"], "")

    def test_write_results_is_deterministic_and_has_clear_summary_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "resultado.csv"
            rows = [
                {"fuente": "B", "tipo": "", "url": "", "metodo": "", "licencia": ""},
                {"fuente": "A", "tipo": "", "url": "", "metodo": "", "licencia": ""},
            ]
            counts = mod.write_results(rows, output, "2026-01-01T00:00:00+00:00")
            with output.open(newline="", encoding="utf-8") as result:
                written = list(csv.DictReader(result))

        self.assertEqual(counts["pendiente_configuracion"], 2)
        self.assertEqual(written[0]["estado"], "pendiente_configuracion")
        self.assertEqual(written[0]["verificado_en"], "2026-01-01T00:00:00+00:00")
        self.assertEqual(list(written[0]), mod.FIELDNAMES)


if __name__ == "__main__":
    unittest.main()
