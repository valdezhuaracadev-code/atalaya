# Equipo de desarrollo del MVP FEN

Este directorio define los agentes especializados del proyecto. Son roles de trabajo reutilizables: no se deben asumir como disponibles automáticamente ni invocar todas las funciones en una sola conversación.

## Principios de coordinación

- Una sola persona-agente se hace responsable por entregable.
- Los cambios pasan por integración y revisión.
- Los agentes no inventan datos, respuestas de fuentes, versiones o estados de infraestructura.
- Los agentes registran decisiones y riesgos en `docs/DECISIONES.md`.
- Las fases no avanzan con pruebas rojas o escaneos de seguridad fallando.
- Los secretos nunca se incluyen en archivos, prompts o conversaciones.
- Cuando una fuente o dependencia no pueda verificarse, se documenta el bloqueo y se propone una alternativa.

## Equipos

| Agente | Responsabilidad principal |
| --- | --- |
| [Orquestador](orquestador.md) | Planificación, dependencias, integración y estado de fases |
| [Arquitectura](arquitectura.md) | Diseño técnico, contratos y mapa del sistema |
| [Datos e Ingesta](datos-ingesta.md) | Fuentes, conectores, trazabilidad y validación de endpoints |
| [Backend](backend.md) | FastAPI, autenticación, API y motor de decisiones |
| [GIS y Ráster](gis-raster.md) | PostGIS, COG, teselas, geometrías y cálculos geoespaciales |
| [Base de Datos y Seguridad](datos-seguridad.md) | Esquemas, migraciones, roles, secretos y controles |
| [Frontend](frontend.md) | Angular, MapLibre, accesibilidad y experiencia móvil |
| [DevOps](devops.md) | Docker, Compose, CI/CD, despliegue y rollback |
| [QA y Rendimiento](qa-rendimiento.md) | Pruebas, carga, aceptación y aislamiento |
| [Observabilidad y Operaciones](observabilidad-operaciones.md) | Métricas, registros, respaldos y alertas |

## Flujo de trabajo

1. El Orquestador descompone el trabajo y asigna responsables.
2. Arquitectura confirma interfaces y límites.
3. Los agentes especializados implementan en ramas o sesiones independientes.
4. Antes de cambiar una interfaz compartida, el agente publica un mensaje de handoff.
5. DevOps prepara el entorno necesario.
6. QA y Seguridad validan el entregable.
7. El agente responsable integra y actualiza documentación.
8. El Orquestador reporta funcionamiento, pendientes y riesgos.

El protocolo completo está en [COMUNICACION.md](COMUNICACION.md).

## Plantilla de asignación

```md
## Objetivo

## Fase

## Responsable

## Entradas

## Alcance incluido

## Fuera de alcance

## Dependencias

## Entregables

## Criterios de salida

## Riesgos/bloqueos
```

## Estado inicial recomendado

Fase 1 en curso con fundaciones locales de Fases 0-4. Bloqueadores conocidos:

- Dominio: por definir.
- VPS/proveedor: por definir.
- Acceso SSH: no disponible.
- Plataforma Git seleccionada: GitHub/GHCR.
- Fuentes oficiales de datos: URL, acceso y licencias por confirmar.

Estos valores no bloquean el desarrollo local ni el diseño de la Fase 0, pero sí el despliegue público HTTPS.
