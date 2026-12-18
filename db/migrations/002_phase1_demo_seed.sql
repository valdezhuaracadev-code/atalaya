INSERT INTO sigrid.datasets (
    dataset_key, title, source_label, source_status, is_demo, crs_epsg, metadata
) VALUES (
    'demo-sigrid-ready',
    'Synthetic Phase 1 SIGRID-ready demo',
    'Synthetic repository fixture; not a real SIGRID/CENEPRED source',
    'demo-only',
    true,
    4326,
    '{"purpose":"deterministic spatial contract fixture","not_a_real_source":true}'::jsonb
)
ON CONFLICT (dataset_key) DO UPDATE SET
    title = EXCLUDED.title,
    source_label = EXCLUDED.source_label,
    source_status = EXCLUDED.source_status,
    is_demo = EXCLUDED.is_demo,
    crs_epsg = EXCLUDED.crs_epsg,
    metadata = EXCLUDED.metadata;

INSERT INTO sigrid.features (
    feature_id, dataset_key, external_id, geom, properties, is_demo
) VALUES
    (
        'demo-sigrid-ready-feature-001',
        'demo-sigrid-ready',
        'synthetic-001',
        ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(
            '{"type":"Polygon","coordinates":[[[20.0,10.0],[20.2,10.0],[20.2,10.2],[20.0,10.2],[20.0,10.0]]]}'
        ), 4326)),
        '{"name":"Synthetic polygon 001","demo":true,"geographic_claim":false}'::jsonb,
        true
    ),
    (
        'demo-sigrid-ready-feature-002',
        'demo-sigrid-ready',
        'synthetic-002',
        ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(
            '{"type":"Polygon","coordinates":[[[20.3,10.0],[20.5,10.0],[20.5,10.2],[20.3,10.2],[20.3,10.0]]]}'
        ), 4326)),
        '{"name":"Synthetic polygon 002","demo":true,"geographic_claim":false}'::jsonb,
        true
    )
ON CONFLICT (feature_id) DO UPDATE SET
    dataset_key = EXCLUDED.dataset_key,
    external_id = EXCLUDED.external_id,
    geom = EXCLUDED.geom,
    properties = EXCLUDED.properties,
    is_demo = EXCLUDED.is_demo;

INSERT INTO sigrid.assets (
    asset_id, dataset_key, asset_kind, repository_uri, crs_epsg, is_demo, metadata
) VALUES (
    'demo-sigrid-ready-geojson',
    'demo-sigrid-ready',
    'GeoJSON',
    'data/demo/sigrid-ready-demo.geojson',
    4326,
    true,
    '{"demo":true,"source":"synthetic repository fixture","not_a_real_source":true}'::jsonb
)
ON CONFLICT (asset_id) DO UPDATE SET
    dataset_key = EXCLUDED.dataset_key,
    asset_kind = EXCLUDED.asset_kind,
    repository_uri = EXCLUDED.repository_uri,
    crs_epsg = EXCLUDED.crs_epsg,
    is_demo = EXCLUDED.is_demo,
    metadata = EXCLUDED.metadata;
