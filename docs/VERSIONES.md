# Versiones

Las versiones siguientes son referencias iniciales tomadas del prompt. Deben verificarse con el gestor de paquetes, registro o GitHub antes de fijarse como dependencias aprobadas.

| Componente | Referencia | Estado |
| --- | --- | --- |
| PostgreSQL/PostGIS | postgis/postgis:19-3.7 | Tag confirmado; pendiente smoke test con extensiones |
| Valkey | valkey/valkey:9.2.2-alpine | Tag confirmado |
| Caddy | caddy:2.11.9-alpine | Tag confirmado |
| Python | 3.14.11-slim | Tag confirmado; se evita 3.15 por compatibilidad del ecosistema GIS |
| FastAPI | 0.168.3 | Ultima estable consultada en PyPI |
| Pydantic | 2.14.4 | Ultima estable consultada en PyPI |
| Uvicorn | 0.58.0 | Ultima estable consultada en PyPI |
| Nginx | nginx:1.31.11-alpine | Tag confirmado |
| Angular | 22.3.4 | Ultima estable consultada en npm; pendiente crear frontend Angular |
| MapLibre GL JS | 6.22.0 | Ultima estable consultada en npm |

## Migracion PostgreSQL

El volumen anterior de PostgreSQL 18 se conserva como volumen Docker existente y no se elimina ni se abre con PostgreSQL 19. PostgreSQL 19/PostGIS 3.7 usa `db_data_v19` como volumen nuevo. Antes de migrar datos reales, ejecutar una migracion respaldada con `pg_upgrade` o el procedimiento operativo aprobado y verificar extensiones.

Registrar para cada componente: fuente de verificacion, version exacta, fecha y resultado. Nada de `latest`.
