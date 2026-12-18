# Tablero FEN

MVP de apoyo a decisiones ante El Niño costero 2026-2027.

Este repositorio comienza por la Fase 0: entorno local reproducible, API y web mínimas, validación de fuentes y documentación base.

## Inicio rápido

Los artefactos requieren Docker con Compose. Antes de usar imágenes en un entorno real, verifica y fija las versiones indicadas en `docs/VERSIONES.md`.

```sh
docker compose up --build
```

La aplicación local queda en `http://localhost:8081/`. El recorrido sugerido para presentarla está en [docs/DEMO.md](docs/DEMO.md).

### Fase 1 (base de datos y activos)

La migración PostGIS se ejecuta desde el repositorio y requiere `DATABASE_URL`:

```sh
alembic upgrade head
```

Los endpoints de activos requieren un JWT HS256 con claims `sub` y `tenant_id`,
y `AUTH_JWT_SECRET` debe proporcionarse mediante el entorno local (no se incluye
un secreto en el repositorio). Si la base o autenticación no están configuradas,
la API responde un error claro; no usa datos o autenticación de demostración.

Servicios locales previstos:

- API: `http://localhost:8081/api/salud`
- Web: `http://localhost:8081/`
- PostgreSQL y Valkey no se publican al exterior.

El frontend es una aplicación Angular 22 standalone creada en
`web/angular-app`, con detección de cambios zoneless y un enfoque ciudadano:
qué está pasando, qué hacer, mapa de avisos oficiales y lluvia prevista de
referencia.

## Equipo

Los roles de trabajo están en [agents/README.md](agents/README.md).

## Documentación

- `docs/ARQUITECTURA.md`
- `docs/VERSIONES.md`
- `docs/MAPA_SISTEMA.md`
- `docs/DECISIONES.md`
- `docs/DEMO.md`
- `docs/PITCH.md`
- `docs/FASE0_PLAN.md`
- `docs/FASE3_FUNDACIONES.md`
- `docs/FASE2_FUNDACIONES.md`
- `docs/FASE4_FUNDACIONES.md`

## Fuentes

`scripts/validar_endpoints.py` valida URLs configuradas sin asumir que existen.
La lista editable está en `data/fuentes.csv`.
