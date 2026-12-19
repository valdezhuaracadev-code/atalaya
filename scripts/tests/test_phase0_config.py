import importlib.util
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
CADDYFILE = ROOT / "Caddyfile"
COMPOSE = ROOT / "compose.yaml"
STATE_VALIDATOR = ROOT / "scripts" / "validar_estado_agentes.py"
DEMO_GEOJSON = ROOT / "data" / "demo" / "sigrid-ready-demo.geojson"
POSTGIS_MIGRATION = ROOT / "db" / "migrations" / "001_phase1_postgis.sql"
DEMO_SEED = ROOT / "db" / "migrations" / "002_phase1_demo_seed.sql"


def load_state_validator():
    spec = importlib.util.spec_from_file_location("validar_estado_agentes", STATE_VALIDATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Phase0ConfigTests(unittest.TestCase):
    def test_caddy_api_route_strips_prefix_and_proxies_api(self):
        caddyfile = CADDYFILE.read_text(encoding="utf-8")

        self.assertIn("handle /api/* {", caddyfile)
        self.assertIn("uri strip_prefix /api", caddyfile)
        self.assertIn("reverse_proxy api:8000", caddyfile)

    def test_caddy_raster_route_proxies_api(self):
        caddyfile = CADDYFILE.read_text(encoding="utf-8")
        self.assertIn("handle /raster/* {", caddyfile)
        self.assertIn("reverse_proxy api:8000", caddyfile)

    def test_compose_declares_phase0_runtime_services(self):
        compose = COMPOSE.read_text(encoding="utf-8")

        for service in ("db:", "cache:", "api:", "web:", "caddy:"):
            self.assertIn(service, compose)
        self.assertIn("8081:80", compose)

    def test_phase1_postgis_contract_is_mounted_and_demo_is_marked(self):
        compose = COMPOSE.read_text(encoding="utf-8")
        migration = POSTGIS_MIGRATION.read_text(encoding="utf-8")
        seed = DEMO_SEED.read_text(encoding="utf-8")
        geojson = json.loads(DEMO_GEOJSON.read_text(encoding="utf-8"))

        self.assertIn("./db/migrations:/docker-entrypoint-initdb.d:ro", compose)
        self.assertIn("CREATE EXTENSION IF NOT EXISTS postgis;", migration)
        self.assertIn("USING gist (geom);", migration)
        self.assertIn("Synthetic repository fixture", seed)
        self.assertTrue(all(feature["properties"]["demo"] for feature in geojson["features"]))
        self.assertTrue(all(feature["properties"]["geographic_claim"] is False for feature in geojson["features"]))

    def test_agent_state_validator_accepts_repository_state(self):
        module = load_state_validator()
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            result = module.main()

        self.assertEqual(result, 0)
        self.assertIn("Estado válido:", stdout.getvalue())

    def test_agent_state_validator_reports_invalid_state_file(self):
        module = load_state_validator()

        class InvalidState:
            def read_text(self, encoding):
                return '{"agentes": []}'

        stderr = io.StringIO()
        with patch.object(module, "STATE", InvalidState()), redirect_stderr(stderr):
            result = module.main()

        self.assertEqual(result, 2)
        self.assertIn("deben ser listas", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
