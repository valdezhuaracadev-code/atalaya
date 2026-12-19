# Procedimiento de restauración y prueba de respaldo — Fase 4

Estado: procedimiento fundacional, no probado.

## Requisitos

- PostgreSQL `pg_dump` y `pg_restore`.
- GnuPG.
- Credenciales de base objetivos y un archivo de frase de paso protegido,
  proporcionados fuera del repositorio.
- Una base vacía o de prueba, nunca producción, para la prueba inicial.

No hay dominios, VPS, proveedores ni secretos reales configurados.

## Respaldo

Desde un host autorizado:

```sh
DATABASE_URL='__REQUIRED_DATABASE_URL__' \
BACKUP_DIR='/ruta/protegida' \
BACKUP_PASSPHRASE_FILE='/ruta/protegida/passphrase' \
scripts/phase4/backup-encrypted.sh
```

El script rechaza placeholders, produce un respaldo PostgreSQL custom cifrado
con GPG y elimina el archivo plano temporal. Guarde el pasaje y los permisos
del directorio fuera del mismo nivel de acceso que el respaldo.

## Prueba de restauración

1. Prepare una base aislada y registre su nombre/fecha del ejercicio.
2. Obtenga un respaldo cifrado generado por el procedimiento anterior.
3. Restaure únicamente en la base de prueba:

```sh
DATABASE_URL='postgresql://usuario@host/base_prueba' \
BACKUP_PASSPHRASE_FILE='/ruta/protegida/passphrase' \
BACKUP_FILE='/ruta/respaldo.gpg' \
scripts/phase4/restore-encrypted.sh
```

4. Compare conteos/tablas críticos contra el origen mediante una consulta aprobada.
5. Prueba una lectura representativa de la aplicación contra la base de prueba.
6. Registre hora, operador, identificador del respaldo, resultado y discrepancias.
7. Destruya o aísle la base de prueba según la política de datos.

No declare éxito hasta que el ejercicio haya finalizado y haya evidencia
verificable. Hasta entonces, no existe una garantía de recuperación probada.

## Prueba automatizada local con Docker

Con Docker y GnuPG disponibles, la prueba aislada puede ejecutarse desde la raíz
del repositorio:

```sh
scripts/phase4/test-restore-docker.sh
```

La prueba crea contenedores PostgreSQL temporales, genera datos ficticios,
exporta y cifra un respaldo, lo restaura en el contenedor objetivo y verifica
una fila esperada. Solo registre éxito si el script termina con el mensaje
“Encrypted Docker backup restore succeeded”. La limpieza automática elimina
los contenedores y archivos temporales. Esta prueba valida el flujo local y no
reemplaza una restauración contra infraestructura ni política de recuperación.
