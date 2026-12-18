CREATE EXTENSION IF NOT EXISTS postgis;

CREATE SCHEMA IF NOT EXISTS sigrid;

CREATE TABLE IF NOT EXISTS sigrid.datasets (
    dataset_key text PRIMARY KEY,
    title text NOT NULL,
    source_label text NOT NULL,
    source_status text NOT NULL,
    is_demo boolean NOT NULL DEFAULT true,
    crs_epsg integer NOT NULL DEFAULT 4326,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT datasets_crs_epsg CHECK (crs_epsg = 4326)
);

CREATE TABLE IF NOT EXISTS sigrid.features (
    feature_id text PRIMARY KEY,
    dataset_key text NOT NULL REFERENCES sigrid.datasets(dataset_key),
    external_id text NOT NULL,
    geom geometry(MultiPolygon, 4326) NOT NULL,
    properties jsonb NOT NULL DEFAULT '{}'::jsonb,
    is_demo boolean NOT NULL DEFAULT true,
    UNIQUE (dataset_key, external_id)
);

CREATE INDEX IF NOT EXISTS sigrid_features_geom_gist
    ON sigrid.features USING gist (geom);

CREATE INDEX IF NOT EXISTS sigrid_features_dataset_idx
    ON sigrid.features (dataset_key);

CREATE TABLE IF NOT EXISTS sigrid.assets (
    asset_id text PRIMARY KEY,
    dataset_key text NOT NULL REFERENCES sigrid.datasets(dataset_key),
    asset_kind text NOT NULL,
    repository_uri text NOT NULL,
    crs_epsg integer NOT NULL DEFAULT 4326,
    is_demo boolean NOT NULL DEFAULT true,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT assets_crs_epsg CHECK (crs_epsg = 4326)
);
