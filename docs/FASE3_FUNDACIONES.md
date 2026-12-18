# Fundaciones de Fase 3

Este documento fija contratos para observabilidad y salud de fuentes. No declara
integraciones realizadas, datos obtenidos ni disponibilidad externa.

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

## Esquemas de eventos

Los JSON Schema fundacionales estan en `docs/schemas/`:

- `source_alert_event.schema.json`: evento de alerta asociado a una fuente.
- `job_alert_event.schema.json`: evento de alerta asociado a un trabajo.

Son contratos de mensaje; no activan un bus, productor ni notificador.

## Observabilidad local opcional

Prometheus, Grafana, Loki y Uptime Kuma no forman parte del perfil base. Activarlos
debe usar perfiles Compose separados y configuraciones/versiones aprobadas:

```sh
docker compose --profile observability up
docker compose --profile uptime up
```

Los nombres anteriores son convenciones propuestas, no afirmaciones de que los
contenedores existan actualmente. Antes de habilitar cualquiera:

1. aprobar imagen y version exacta;
2. agregar configuracion y persistencia;
3. definir alcance de red y publicacion;
4. revisar secretos y retencion;
5. agregar healthchecks y pruebas de Compose.

El repositorio no incluye integraciones ni dashboards operativos de estos productos
en esta fase.

## Bloqueadores

- SENAMHI: falta confirmacion documentada de acceso; no hay URL aprobada en este
  contrato.
- CDC-MINSA: formato de intercambio pendiente.
- Observabilidad: no hay configuracion, version, red ni persistencia aprobadas.
- Integraciones y datos: no se implementan ni se afirman en estas fundaciones.
