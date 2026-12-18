# Fundaciones locales de Fase 2

Este documento describe únicamente componentes demostrables sin servicios externos.
No constituye despliegue ni integración operativa.

## Valkey

`compose.yaml` configura el nombre de servicio interno `cache`, expone `VALKEY_URL`
a la API y no publica ese servicio al exterior. La API incluye un cliente mínimo
Valkey para comprobar conectividad con PING; caché, limitación de tasa y SSE siguen
siendo stubs locales en memoria. Los endpoints:

- `POST /fase2/cache/demo`
- `POST /fase2/rate-limit/evaluar`
- `GET /fase2/sse/demo`
- `GET /fase2/valkey`

`GET /fase2/valkey` realiza un PING contra `VALKEY_URL`. Responde 200 con
`connected=true` únicamente si el PING respondió, y 503 `cache_unavailable` si no
hay configuración, dependencia o respuesta. Esta comprobación no convierte caché
en fuente de verdad: PostgreSQL permanece fuente persistente y Valkey solo almacén
transitorio.

El chequeo reproducible `python scripts/test_valkey_compose.py` prueba el
despliegue Compose local mediante `docker compose exec`.

## Fuentes y fixtures

`data/phase2/fuentes.json` registra lluvia y NOAA con `contacted=false`.
No se realizan solicitudes de red desde estas fundaciones.

`data/phase2/lluvia_demo_10_dias.json` es sintético y está identificado como
`fixture_sintetico_no_observado`. Sus ceros son datos de contrato, no mediciones ni
pronósticos. `lluvia_demo_10_dias.json` valida el contrato de diez días
`lluvia-10-dias/v1`.
El endpoint `GET /fase2/lluvia/demo-10-dias` aplica el modelo Pydantic y valida
diez fechas consecutivas. NOAA se anuncia explícitamente como no configurado:
`GET /fase2/noaa/estado` describe disponibilidad y `GET /fase2/noaa/datos`
responde 503 sin contacto externo.

## Umbrales y acciones

`rules.py` contiene modelos Pydantic y un motor determinista mínimo. Los datos
`umbrales_acciones_demo.json` son demostrativos y no son umbrales operativos.
`GET /fase2/umbrales` expone el registro y
`POST /fase2/reglas/evaluar` evalúa métricas contra ese registro de forma
determinista, sin generar recomendaciones operativas.

## COG/raster

`data/phase2/raster_sources.json` mantiene estados explícitos del registro raster;
actualmente contiene únicamente un placeholder `not_configured` y no registra COGs
fabricados ni proveedores/contactos no verificados. `/fase2/raster/fuentes` expone
ese registro.

`scripts/inspect_cog.py [archivo-local]` inspecciona metadatos y realiza
controles estructurales básicos con Rasterio cuando hay un raster. Sin Rasterio
o sin ruta, devuelve estado `not_configured`, `count: 0` y código 0; no afirma
integración ni disponibilidad. No afirma validez COG autoritativa:
la disposición de IFD requiere un validador COG autoritativo. No hay ningún
GeoTIFF/COG local encontrado en el repositorio en esta inspección.
`raster.inspect_cog` continúa siendo explícitamente no implementado.

## Bloqueos

- No se proporcionaron credenciales, catálogos finales ni contactos válidos para NOAA.
- No se identificó un proveedor oficial/configurado de lluvia.
- Falta definir el contrato de producción de COG/raster y su estrategia de acceso.
- No se realizó una validación COG autoritativa porque no se proporcionó un raster
  local ni está disponible un validador COG de IFD en el entorno.
