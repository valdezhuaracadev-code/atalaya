# Checklist de revisión de seguridad — Fase 4

Marque únicamente con evidencia. Estado inicial: pendiente/no evaluado.

## Secretos y configuración
- [ ] No hay secretos, tokens ni frases de paso en git ni artefactos de build.
- [ ] Secretos de runtime tienen dueño, almacenamiento y rotación definidos.
- [ ] Las interfaces de correo/Telegram/PDF están deshabilitadas hasta aprobación.

## Acceso y despliegue
- [ ] SSH usa autenticación fuerte; acceso administrativo documentado.
- [ ] Puertos innecesarios cerrados y firewall con mínimo privilegio.
- [ ] HTTPS/TLS configurado en el dominio elegido; certificados tienen monitoreo.
- [ ] Despliegue no expuesto antes de controles y revisión.

## Aplicación
- [ ] Dependencias actualizadas y escaneo de imágenes/documentación completado.
- [ ] Autenticación/autorización revisadas, sin secretos por defecto.
- [ ] Entradas, cargas y consultas validadas; límites y manejo de errores definidos.
- [ ] Logs no contienen datos sensibles ni frases de paso.

## Datos y recuperación
- [ ] Respaldos cifrados con claves separadas y permisos mínimos.
- [ ] Prueba de restauración realizada contra entorno aislado.
- [ ] Retención y borrado seguro definidos.

## Operación
- [ ] Responsables de alertas y respuesta a incidentes definidos.
- [ ] Umbrales y canales tienen prueba controlada; ningún canal real activo sin aprobación.
- [ ] Proceso de vulnerabilidades, parcheo y rollback documentado.

## Evidencia

Complete por ítem: responsable, fecha, comando/evidencia, hallazgo y excepción.
