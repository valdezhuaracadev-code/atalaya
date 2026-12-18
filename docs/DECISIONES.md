# Decisiones

## Fase 0

- Plataforma Git seleccionada: GitHub/GHCR.
- El despliegue publico queda pendiente de dominio, proveedor/VPS y acceso SSH.
- Las fuentes no se consideran integradas hasta verificar sus URLs reales y condiciones de acceso.
- El scaffold local usa PostgreSQL/PostGIS, Valkey, FastAPI, Nginx/Caddy y no publica db/cache.
- Las versiones de imagen/dependencia deben verificarse antes de declarar el entorno reproducible.
- El frontend tendrá una arquitectura Angular modular por features con adapter de mapa; el backend sera modular dentro de FastAPI para evitar microservicios prematuros.
