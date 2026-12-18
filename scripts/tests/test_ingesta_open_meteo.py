import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "ingesta_open_meteo.py"
SPEC = importlib.util.spec_from_file_location("ingesta_open_meteo", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def payload_demo() -> dict:
    return {
        "latitude": -12.056238,
        "longitude": -77.06198,
        "timezone": "America/Lima",
        "daily": {
            "time": [f"2026-01-{day:02d}" for day in range(1, 11)],
            "precipitation_sum": [0.5 * day for day in range(1, 11)],
        },
    }


def test_normalizar_valida_contrato_y_marca_no_oficial():
    snapshot = mod.normalizar(
        payload_demo(), -12.05, -77.05, "2026-12-18T00:00:00+00:00", "Lima, Perú"
    )

    pronostico = snapshot["pronostico"]
    assert pronostico["contrato"] == "lluvia-10-dias/v1"
    assert len(pronostico["dias"]) == 10
    assert all(day["estado"] == "modelo" for day in pronostico["dias"])
    assert pronostico["origen_datos"] == "modelo_meteorologico_internacional_no_oficial"

    procedencia = snapshot["procedencia"]
    assert procedencia["oficial"] is False
    assert procedencia["lugar"] == "Lima, Perú"
    assert "CC BY 4.0" in procedencia["licencia"]
    assert procedencia["consultado_en"] == "2026-12-18T00:00:00+00:00"


def test_normalizar_rechaza_serie_incompleta():
    payload = payload_demo()
    payload["daily"]["time"] = payload["daily"]["time"][:9]
    payload["daily"]["precipitation_sum"] = payload["daily"]["precipitation_sum"][:9]

    try:
        mod.normalizar(payload, -12.05, -77.05, "2026-12-18T00:00:00+00:00")
    except ValueError:
        return
    raise AssertionError("una serie de 9 días no cumple el contrato de 10 días")
