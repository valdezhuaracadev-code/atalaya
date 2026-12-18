# Plan de Fase 0

## Objetivo

Obtener una base local demostrable y preparar CI/servidor sin afirmar despliegues que no hayan sido ejecutados.

## Trabajo incluido

1. Repositorio y estructura base.
2. Compose local con db, cache, api, web y caddy.
3. API y web de prueba.
4. Script de validacion de endpoints.
5. Documentacion inicial de versiones y mapa del sistema.
6. CI basica y escaneos pendientes de implementacion.
7. Preparacion de servidor pendiente de proveedor/acceso.

## Criterios de salida locales

- `docker compose config` acepta la configuracion.
- `docker compose up --build` levanta los servicios.
- `/api/salud` responde.
- La web responde por Caddy.
- db y cache no tienen puertos publicados.
- El script genera el CSV sin asumir fuentes disponibles.

## Bloqueos externos

- Dominio por definir.
- VPS/proveedor por definir.
- Acceso SSH no disponible.
- URLs reales y accesos de fuentes por verificar.
