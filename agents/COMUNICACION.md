# Comunicacion entre agentes

Los agentes deben coordinarse; no basta con ejecutar tareas en sesiones aisladas.

## Objetivo

Evitar contradicciones entre API, frontend, Compose, CI y documentacion. Cada agente conoce el estado verificable de los otros agentes antes de integrar.

## Mensaje de handoff

Antes de entregar o cambiar una interfaz compartida, cada agente publica un handoff:

```md
## De
## Para
## Entregable
## Cambios
## Interfaces afectadas
## Comandos de validacion
## Resultado
## Pendientes
## Riesgos/bloqueos
## Archivos tocados
## Sigue sin responder
```

## Ejemplos de rutas compartidas

- Backend -> Frontend: rutas, schemas, códigos de error y auth.
- Backend -> QA: casos, fixtures y criterios de aislamiento.
- DevOps -> Backend/Frontend/Web: imágenes, variables, puertos y healthchecks.
- Datos e Ingesta -> Backend/GIS: contratos de fuentes y formato de datos.
- Seguridad -> todos: reglas de secretos, permisos y hallazgos.
- Arquitectura -> todos: límites de módulos y decisiones.

## Reglas

1. Una interfaz compartida no se cambia sin informar a sus consumidores.
2. Ningún agente declara terminado un entregable con validación pendiente.
3. Los resultados incluyen comandos ejecutados y salida relevante.
4. Un bloqueo se entrega al Orquestador con alternativas y responsable siguiente.
5. Los secretos nunca se incluyen en handoffs.
6. Un agente no borra ni deshace trabajo de otro sin un handoff de integración.
7. Los agentes deben reconciliar cambios sobre el mismo archivo antes de continuar.

## Ciclo recomendado

```mermaid
sequenceDiagram
  participant O as Orquestador
  participant A as Agente productor
  participant R as Agente receptor
  participant Q as QA/Seguridad
  O->>A: Asigna objetivo y criterios
  A->>R: Publica handoff de interfaz
  R-->>A: Confirma compatibilidad o solicita ajuste
  A->>A: Implementa y verifica
  A->>Q: Solicita validacion
  Q-->>O: Resultado, pendientes y riesgos
  O->>A: Integra o devuelve trabajo
```

## Estado compartido

El Orquestador mantiene un registro corto por fase en `docs/FASE0_PLAN.md` o el plan correspondiente:

- responsable;
- estado;
- último handoff;
- validaciones;
- pendiente;
- bloqueo.

El estado machine-readable vive en `agents/estado-fase0.json` y el Orquestador lo
actualiza al recibir o cerrar handoffs. `scripts/validar_estado_agentes.py`
comprueba agentes, estados y handoffs minimos.

## Sesiones disponibles

Si el entorno permite agentes concurrentes, el Orquestador los ejecuta en paralelo solo cuando no comparten los mismos archivos o contratos. Los cambios sobre contratos compartidos deben secuenciarse:

1. Arquitectura publica el contrato.
2. Backend y frontend producen según el contrato.
3. QA verifica integración.
4. DevOps verifica Compose/CI.
