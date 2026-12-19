CREATE TABLE IF NOT EXISTS sigrid.distrito_geometria (
    ubigeo char(6) PRIMARY KEY,
    nombre text,
    geom geometry(MultiPolygon, 4326) NOT NULL,
    fuente_url text NOT NULL,
    cargado_en timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS distrito_geometria_geom_gist
    ON sigrid.distrito_geometria USING gist (geom);
