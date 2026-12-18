# Base Phase 1 PostGIS/SIGRID

## Alcance

Esta base crea un esquema `sigrid`, tablas mínimas de datasets, features y assets,
la extensión PostGIS y un índice GiST sobre geometrías. Es infraestructura de
contrato/reproducción; no es una integración ni una afirmación de cobertura real.

Los archivos bajo `db/migrations` son SQL de migración y, con Compose, se montan
como scripts de inicialización de una base nueva. No son ejecutados por la API.
Los consumidores deben seguir los contratos de repositorio (`sigrid.datasets`,
`sigrid.features`, `sigrid.assets`) en lugar de depender de archivos backend.

## CRS y geometrías

- CRS interno y de contrato: EPSG:4326 (WGS 84), coordenadas lon/lat.
- Las columnas geográficas usan `geometry(MultiPolygon, 4326)`.
- El GiST está en `sigrid.features(geom)`.
- Se debe validar/transformar cualquier dato entrante antes de cargarlo; esta
  base no declara una transformación para fuentes reales.
- El asset de demo es GeoJSON; en ausencia de miembro `crs`, GeoJSON sigue el
  acuerdo lon/lat WGS 84 usado por este contrato.

## Fuente y estado

No se contactó, obtuvo ni validó CENEPRED/SIGRID ni otra fuente real para esta
tarea. El dataset, features y asset incluidos son fixtures sintéticos,
determinísticos y marcados `is_demo=true` / `"demo": true`.

El nombre SIGRID-ready describe compatibilidad estructural solamente. No indica
que los datos sean oficiales, reales, completos, vigentes ni autorizados.

## Asset demo

`data/demo/sigrid-ready-demo.geojson` contiene dos polígonos sintéticos sin
afirmación geográfica ni vínculo con una ubicación real. Los valores SQL de
`db/migrations/002_phase1_demo_seed.sql` son su reflejo determinístico.

## Aplicación

Una base nueva con Compose aplica los scripts al inicializar el volumen:

```sh
docker compose up -d db
docker compose exec db psql -U "${POSTGRES_USER:-atalaya}" -d "${POSTGRES_DB:-atalaya}" \
  -c "select indexname from pg_indexes where schemaname='sigrid' and tablename='features';"
```

La variable de entorno puede requerirse según el shell; use las mismas credenciales
de Compose. Para una base existente, revise/aplique los scripts como migración
administrada en lugar de asumir que se ejecutan de nuevo.

## Handoff

- A Backend/Arquitectura: tablas y columnas son contratos; no se añadieron rutas ni
  dependencias a backend.
- A Datos/Ingesta: ninguna fuente real está aprobada; solo fixture demo.
- A Frontend: el GeoJSON es un asset demo; no debe presentarse como dato oficial.
- Bloqueo: términos, URL/licencia y metadatos reales de SIGRID pendientes de
  confirmación externa. No se afirma disponibilidad real.
