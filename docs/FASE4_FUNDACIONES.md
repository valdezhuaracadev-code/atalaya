# Fundaciones Fase 4

Se incluyen interfaces/adaptadores de alertas, interfaz de PDF, scripts cifrados
de respaldo/restauración, procedimiento de restauración, carga k6 y checklist
de seguridad. Los adaptadores están deshabilitados y no realizan llamadas.

## Artefactos

- Interfaces: `api/app/phase4_foundations.py`
- Alertas: correo y Telegram sin proveedor; ambas lanzan error si se invocan.
- PDF: adaptador deshabilitado; no genera documentos.
- Respaldos: `scripts/phase4/backup-encrypted.sh`,
  `scripts/phase4/restore-encrypted.sh`
- Procedimiento: `docs/FASE4_RESTORACION_RESPALDOS.md`
- Carga k6: `tests/performance/phase4-smoke.js`
- Seguridad: `docs/FASE4_SEGURIDAD_CHECKLIST.md`

## Ejecución k6

k6 no tiene objetivo por defecto. Proporcione solo un entorno autorizado:

```sh
BASE_URL='https://entorno-autorizado.example' \
tests/performance/run-phase4-smoke.sh
```

El wrapper usa k6 instalado o, si no está disponible, el contenedor
`grafana/k6:latest`. No inicia ni aprueba un destino; `BASE_URL` debe señalar
un entorno autorizado.

Umbrales iniciales: tasa de error HTTP <1%, p95 <500 ms y checks >99%.
Los resultados deben revisarse; un script exitoso no constituye autorización ni
aceptación de producción.

## Bloqueadores de despliegue

- **Dominio:** no definido/aprobado ni DNS configurado.
- **VPS:** proveedor, capacidad y ubicación no seleccionados/aprobados.
- **SSH:** acceso, usuarios, claves y procedimiento no disponibles.

Consecuencia: no se puede afirmar despliegue público, HTTPS, operación remota
ni restauración en infraestructura real. Estos bloques deben cerrarse fuera del
repositorio mediante responsables autorizados.
