# Guía de demostración

Objetivo: presentar el MVP local con **avisos oficiales reales de SENAMHI** y un
pronóstico de lluvia de referencia, sin desplegar en producción todavía.

## Arranque

```sh
docker compose up --build
```

- Web + API tras Caddy: `http://localhost:8081/`
- Salud de la API: `http://localhost:8081/api/salud`
- Documentación OpenAPI interactiva: `http://localhost:8081/api/docs`

Parar: `docker compose down` (los datos quedan en el volumen `db_data_v19`).

## Recorrido sugerido (5-8 minutos)

1. **Portada**: cabecera compacta y, debajo, la alerta en una franja con el
   nivel más alto publicado por SENAMHI (rojo = nivel más alto), un titular
   corto (p. ej. "Quebradas y crecidas de ríos en alerta"), el conteo de avisos
   y el botón grande **"¿Qué hacer?"** que abre una ventana con las
   recomendaciones textuales de SENAMHI.
2. **Mapa** (justo debajo de la alerta, visible en la primera pantalla): los
   avisos oficiales ya están dibujados sobre OpenStreetMap y coloreados por
   nivel (rojo el más alto), con leyenda de niveles y conteos. Al tocar una
   zona o un punto se abre un detalle de solo texto: nivel, dónde, qué está
   pasando, qué hacer y fecha de emisión. Herramientas: zoom, brújula, escala,
   pantalla completa, "Centrar en el Perú" y "Medir distancia" (clic en el
   mapa o Enter en el centro; "Limpiar" reinicia). El botón **"Agua satelital"**
   añade una capa experimental de agua probable derivada de Sentinel-1
   (17 dic 2026) sobre Piura: se descarga solo al activarla, el mapa se
   encuadra en la zona y la leyenda aclara que no es una alerta ni una
   medición oficial de inundación.
3. **Dónde está pasando** (`#zonas`): resumen de alcance con los avisos
   oficiales vigentes (departamentos y avisos sin departamento), seguido de
   tarjetas calmas por lugar con franja de color según el nivel publicado y
   su etiqueta textual. Cada tarjeta abre provincias y distritos; al final,
   "Avisos por tipo" en tarjetas compactas y el desplegable
   "Ver detalle de los avisos".
4. **Infografía para redes** (`#infografia`): elige tema (por ejemplo,
   lluvia, ríos, calor, heladas o viento) y ámbito (nacional o un
   departamento). Se genera un PNG de 1080 × 1350 con los avisos oficiales
   vigentes agrupados por nivel publicado, recomendaciones textuales de
   SENAMHI y fecha de consulta. Incluye **"Descargar PNG"** y, si el
   navegador lo permite, **"Compartir"**.
5. **Lluvia prevista** (`#lluvia`): respuesta rápida con el pronóstico de
   referencia de Open-Meteo (**no oficial**): titular ("Sí, se prevén
   lluvias" o "No se prevén lluvias"), punto de consulta visible (nombre del
   lugar y coordenadas; si no hay nombre, solo las coordenadas), acumulado,
   días con lluvia y máximo, más un gráfico animado de barras por día en
   milímetros. Se puede cambiar el punto: escribe una **ciudad o distrito**
   (por ejemplo Piura) o pulsa **"Usar mi ubicación"** para consultar el
   pronóstico de tu posición. No es un aviso oficial de SENAMHI. El pie
   indica fuente, licencia, fecha de consulta y coordenadas del punto.
6. **Acerca de Atalaya FEN** (`#detalles-tecnicos`, plegado): qué hace y qué no
   hace el producto, estado del servicio, procedencia de los avisos,
   licencia/URL del pronóstico y atribución del mapa base.
7. **API** (`http://localhost:8081/api/docs`): contrato OpenAPI. Los avisos
   oficiales se sirven en `GET /fase1/senamhi/avisos` (cuatro familias del WFS
   público de SENAMHI). La infografía se consulta en
   `GET /fase1/senamhi/infografia/opciones` y
   `GET /fase1/senamhi/infografia?tema=...&ambito=...` (PNG). La lluvia de un
   punto se consulta en `GET /fase2/lluvia/punto?q=Piura` o
   `?lat=...&lon=...`. La máscara satelital experimental se sirve en
   `GET /fase2/satelite/sentinel1/agua`. Los endpoints de
   fixtures (`/fase1/sigrid/demo`, `/fase2/lluvia/demo-10-dias`,
   `/fase2/umbrales`) siguen existiendo solo como contrato/pruebas y **no se
   muestran en la interfaz**.

## Qué no afirmar

- Que Atalaya genera alertas o reclasifica el nivel de los avisos: solo muestra
  los avisos oficiales de SENAMHI tal como se publican.
- Que Open-Meteo es una fuente oficial: es un modelo internacional de
  referencia, con licencia CC BY 4.0 y atribución visible.
- Que existe despliegue público: dominio, VPS y HTTPS están pendientes.
- Que los endpoints de fixtures son datos operativos: la interfaz ya no los
  consume.

## Estado de apoyo

- Pruebas: `python -m pytest tests scripts/tests` y `npm test` en `web/angular-app`.
- Validación de agentes: `python scripts/validar_estado_agentes.py`.
- Aviso legal: producto de apoyo a la decisión; no reemplaza avisos oficiales.
