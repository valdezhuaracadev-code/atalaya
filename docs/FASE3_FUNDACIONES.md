# Fundaciones de Fase 3

Este documento fija contratos para observabilidad y salud de fuentes. No declara
integraciones realizadas, datos obtenidos ni disponibilidad externa.

## Registro de estado de fuentes

`data/source_status_registry.json` es el registro fundacional versionado. No contiene
URLs externas, credenciales, datos de muestra ni instrucciones de contacto. Sus
banderas `url_configured`, `format_validated`, `license_validated` y `contacted`
evitan que una ausencia de evidencia se interprete como disponibilidad.

## Inventario de URLs externas

Se verificaron los archivos de registro/configuracion de fuentes incluidos en el
repositorio (`data/fuentes.csv` y `data/source_status_registry.json`): no tienen
URLs externas configuradas. Los campos `url` de `data/fuentes.csv` estan vacios.
Esto no es una afirmacion sobre todos los textos, dependencias o metadatos del
repositorio, sino sobre las fuentes externas registradas.

No se contacto ninguna fuente externa. No existe acceso explicito ni credenciales
suministradas para hacerlo.

## Vista de salud de fuentes

`GET /fuentes/salud` devuelve:

- `fuentes`: lista de entradas `{fuente, estado, motivo}`.
- `aviso`: descargo de responsabilidad.

Estados fundacionales:

- `confirmacion_acceso_pendiente`: acceso solicitado o por confirmar.
- `sin_validar`: no existe validacion aprobada.

SENAMHI se representa con `confirmacion_acceso_pendiente` y el contrato no incluye
URLs, credenciales ni condiciones de acceso.

CDC-MINSA se representa como `sin_validar` y con formato pendiente de definicion;
no se afirma formato, estructura ni disponibilidad.

No se considera integrada una fuente mientras su URL, acceso/licencia y formato no
hayan sido validados mediante un proceso aprobado.

## Contrato de UI de salud

La UI puede mostrar una lista o tabla con columnas:

| Campo | Presentacion |
| --- | --- |
| fuente | Nombre mostrado |
| estado | Etiqueta legible derivada del contrato |
| motivo | Texto explicativo |

La UI debe presentar `aviso`, no debe mostrar enlaces a fuentes a partir de este
contrato y no debe traducir `sin_validar` o `pendiente` a disponible/no disponible
sin una comprobacion independiente. Recomendacion visual: no mostrar semaforos
verde/rojo hasta que exista evidencia de comprobacion.

El contrato ejecutable resumido esta en
`docs/contracts/source_health_contract.json`. `GET /fuentes/{fuente_id}/salud`
devuelve una entrada individual; una fuente ausente devuelve 404.

## Importacion manual asistida

La importacion manual asistida requiere una entrega de metadatos y artefactos,
no una conexion automatica. El esquema de contrato es
`docs/schemas/manual_source_import_contract.schema.json`. La entrega debe registrar:

- identificador de importacion y fuente;
- modo `manual_assisted`;
- operador y fecha de recepcion;
- referencias de procedencia;
- identificador y SHA-256 de cada artefacto;
- comprobaciones de formato/licencia y errores;
- estado de recepcion, validacion, rechazo o importacion.

Una URL de origen no es obligatoria ni se debe inferir. El contrato no autoriza
descargas ni establece que el artefacto haya sido obtenido de la fuente oficial.

## Reintentos y trabajos

`docs/schemas/retry_job.schema.json` describe trabajos de descarga, importacion y
validacion sin ejecutar operaciones ni afirmar que el trabajo existe. Reintentos
deben limitar intentos, registrar intento actual y proximo intento, aplicar
backoff aprobado y conservar el error. Las estrategias disponibles son `none`,
`fixed` y `exponential_backoff`; ninguna se activa por este documento.

## Esquemas de eventos

Los JSON Schema fundacionales estan en `docs/schemas/`:

- `source_alert_event.schema.json`: evento de alerta asociado a una fuente.
- `job_alert_event.schema.json`: evento de alerta asociado a un trabajo.

Son contratos de mensaje; no activan un bus, productor ni notificador.

## Observabilidad local opcional

Prometheus, Grafana y Uptime Kuma no forman parte del perfil base. El repositorio
incluye un unico perfil Compose ligero `observability` para una ejecucion local
fundacional:

```sh
docker compose --profile observability up -d
```

Las imagenes exactas verificadas mediante manifiesto son
`prom/prometheus:v3.5.0`, `grafana/grafana:12.2.0` y
`louislam/uptime-kuma:1.23.16-alpine`. El perfil publica Prometheus en
`localhost:9090`, Grafana en `localhost:3000` y Uptime Kuma en
`localhost:3001`. Grafana se provisiona con la fuente Prometheus, pero no se
afirma ni incluye un dashboard operativo. Uptime Kuma requiere configuracion
manual de sus monitores; no se afirma que haya monitores preconfigurados.

La API publica `/metrics` con metricas HTTP y gauges fundacionales de API,
fuentes y trabajos. El archivo `observability/prometheus/alerts.yml` contiene
alertas de target API caido, fuentes no validadas y trabajos no saludables/sin
exito registrado. Estas son reglas fundacionales, no una integracion de
notificacion ni evidencia de que las fuentes esten disponibles. Los secretos
locales deben sustituirse mediante variables de entorno; no usar las credenciales
predeterminadas fuera de desarrollo.

Pruebas de configuracion previstas:

```sh
docker compose --profile observability config --quiet
docker run --rm --entrypoint /bin/promtool -v "${PWD}/observability/prometheus:/etc/prometheus:ro" prom/prometheus:v3.5.0 check config /etc/prometheus/prometheus.yml
docker run --rm --entrypoint /bin/promtool -v "${PWD}/observability/prometheus:/etc/prometheus:ro" prom/prometheus:v3.5.0 check rules /etc/prometheus/alerts.yml
```

## Bloqueadores

- SENAMHI: falta confirmacion documentada de acceso y suministro explicito de
  acceso; no hay URL externa aprobada/configurada en el registro.
- CDC-MINSA: formato de intercambio pendiente y URL/acceso/licencia sin validar.
- Datos y URLs oficiales: no se proporcionaron URLs externas ni autorizacion
 /acceso explicito para contactarlas.
- Observabilidad: falta validar en ejecucion los contenedores, permisos de
  persistencia y destinos de notificacion; Uptime Kuma no tiene monitores
  provisionados.
- Integraciones y datos: no se implementan ni se afirman en estas fundaciones.

## Probes públicos NOAA/CHIRPS

`scripts/sources_noaa_chirps.py` prueba NOAA OISST ERDDAP y el catálogo CHIRPS,
escribe trazabilidad básica y puede guardar respuestas crudas bajo
`data/raw/` mediante `--save-dir`.

Estado actual:

- NOAA OISST: consulta ERDDAP mínima probada y respuesta persistida localmente.
- CHIRPS: catálogo candidato identificado; no hubo respuesta desde el entorno
  actual por timeout.
- Los probes no prueban normalización, vigencia operativa, licencias completas
  ni disponibilidad continua.

## Evidencia local de ejecucion

El perfil `observability` se inicio localmente y Prometheus, Grafana y Uptime
Kuma respondieron en sus puertos. Prometheus confirmo el target
`atalaya-api:8000/metrics` con `health: up`.

Esto no implica que los dashboards, alertas/notificaciones, monitoreo externo
o fuentes esten operativos: no se incluye un dashboard operativo, Uptime Kuma
no tiene monitores provisionados y no se verifico entrega de notificaciones.
