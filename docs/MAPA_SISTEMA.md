# Mapa del sistema

## Estado

Primera version de la Fase 0. Debe actualizarse con cambios de codigo en el mismo commit.

## Servicios locales iniciales

```mermaid
flowchart LR
  U[Usuario] --> C[Caddy]
  C --> W[Web estatica]
  C -->|/api/*| A[FastAPI]
  A --> DB[(PostgreSQL + PostGIS)]
  A --> V[(Valkey)]

  subgraph publica
    C
    W
    A
  end

  subgraph interna
    DB
    V
  end
```

## Tabla de servicios

| Servicio | Imagen/fuente | Puerto interno | Publicacion | Volumenes | Secretos/variables | Healthcheck |
| --- | --- | --- | --- | --- | --- | --- |
| db | postgis/postgis:19-3.7 | 5432 | No | db_data_v19 | POSTGRES_* | pg_isready |
| cache | valkey/valkey:9.2.2-alpine | 6379 | No | Ninguno | ACL/password por definir | valkey-cli ping |
| api | Python 3.14.11/FastAPI 0.168.3 | 8000 | No directamente | Ninguno | DATABASE_URL | /salud |
| web | Angular 22.3.4 construido con Node 24 y servido por nginx:1.31.11-alpine | 80 | No directamente | Ninguno | Ninguno | wget local |
| caddy | caddy:2.11.9-alpine | 80 | 8081 local | Caddyfile | TLS en produccion | wget local |

## Fuentes

| Fuente | Acceso | Frecuencia | Licencia | Estado |
| --- | --- | --- | --- | --- |
| ENFEN/IMARPE | Pendiente de URL real | Pendiente | Pendiente | Sin validar |
| SENAMHI | Pendiente de URL real/acceso | Pendiente | Pendiente | Sin validar |
| CENEPRED/SIGRID | Pendiente de URL real/terminos | Pendiente | Pendiente | Sin validar |
| NOAA OISST | Pendiente | Pendiente | Pendiente | Sin validar |
| NASA IMERG | Pendiente | Pendiente | Pendiente | Sin validar |
| CHIRPS | Pendiente | Pendiente | Pendiente | Sin validar |
| CDC-MINSA | Pendiente de formato/acceso | Pendiente | Pendiente | Sin validar |
| OpenStreetMap (mapa base) | Teselas públicas HTTPS | En vivo al usar el mapa | ODbL con atribución | Integrado como mapa base de contexto (sin datos FEN) |
| Open-Meteo | API pública HTTPS | Snapshot manual | CC BY 4.0 | Integrado como modelo internacional no oficial |
| SENAMHI Avisos Hidrológicos (WFS) | GeoServer WFS público | En vivo con caché breve | Por confirmar | Integrado como capa oficial de avisos |
| NOAA GFS (NOMADS) | CGI NOMADS | Pendiente | Dominio público (NOAA) | Validado; conector GRIB pendiente |

## Entornos

| Entorno | Dominio | Despliegue |
| --- | --- | --- |
| Local | localhost | Docker Compose |
| Staging | Por definir | GitHub Actions, rama develop |
| Produccion | Por definir | GitHub Actions por tag, aprobacion manual |
