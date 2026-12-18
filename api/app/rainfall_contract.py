from datetime import date

from datetime import timedelta

from pydantic import BaseModel, ConfigDict, Field, model_validator


class LluviaDia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha: date
    valor_mm: float | None = Field(default=None, ge=0)
    estado: str = "sin_dato"


class PronosticoDiezDias(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contrato: str = "lluvia-10-dias/v1"
    fuente: str
    origen_datos: str
    aviso: str | None = None
    dias: list[LluviaDia] = Field(min_length=10, max_length=10)

    @model_validator(mode="after")
    def validate_ten_day_contract(self) -> "PronosticoDiezDias":
        if self.contrato != "lluvia-10-dias/v1":
            raise ValueError("contrato no soportado")
        if len(self.dias) != 10:
            raise ValueError("se requieren exactamente diez días")
        if any(
            current.fecha != previous.fecha + timedelta(days=1)
            for previous, current in zip(self.dias, self.dias[1:])
        ):
            raise ValueError("los días deben ser consecutivos")
        if len({day.fecha for day in self.dias}) != 10:
            raise ValueError("las fechas deben ser únicas")
        return self
