CREATE TABLE IF NOT EXISTS sigrid.aviso_senamhi (
    id integer PRIMARY KEY,
    numero integer NOT NULL,
    year integer NOT NULL,
    map_number integer NOT NULL,
    start_date timestamptz,
    end_date timestamptz,
    emission_date date,
    pmtiles_url text NOT NULL,
    source_layer text,
    max_zoom integer,
    bbox jsonb,
    geom geometry(Polygon, 4326),
    fuente_url text NOT NULL,
    cargado_en timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS aviso_senamhi_geom_gist
    ON sigrid.aviso_senamhi USING gist (geom);

CREATE INDEX IF NOT EXISTS aviso_senamhi_dates_idx
    ON sigrid.aviso_senamhi (start_date, end_date);
