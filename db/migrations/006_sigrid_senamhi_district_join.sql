CREATE TABLE IF NOT EXISTS sigrid.distrito_aviso_senamhi (
    ubigeo char(6) NOT NULL,
    senamhi_aviso_id integer NOT NULL,
    fondes_riesgo text,
    interseccion geometry(MultiPolygon, 4326),
    area_interseccion_km2 double precision,
    cargado_en timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (ubigeo, senamhi_aviso_id)
);

CREATE INDEX IF NOT EXISTS distrito_aviso_senamhi_intersection_gist
    ON sigrid.distrito_aviso_senamhi USING gist (interseccion);
