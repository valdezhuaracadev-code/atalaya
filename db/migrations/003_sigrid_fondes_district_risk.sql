CREATE TABLE IF NOT EXISTS sigrid.fondes_district_risk (
    numero integer NOT NULL,
    departamento text NOT NULL,
    provincia text NOT NULL,
    distrito text NOT NULL,
    ubigeo char(6) PRIMARY KEY,
    riesgo text NOT NULL,
    documento text NOT NULL,
    fuente_url text NOT NULL,
    vigente_desde date,
    vigente_hasta date,
    cargado_en timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT fondes_risk_level CHECK (
        riesgo IN ('Muy Bajo', 'Bajo', 'Medio', 'Alto', 'Muy Alto')
    )
);

CREATE INDEX IF NOT EXISTS fondes_district_risk_level_idx
    ON sigrid.fondes_district_risk (riesgo);

CREATE INDEX IF NOT EXISTS fondes_district_risk_department_idx
    ON sigrid.fondes_district_risk (departamento, provincia, distrito);
