# Atalaya FEN · pitch y guion de demo

> Estado: MVP local, sin despliegue público. Este documento describe lo que el
> producto hace hoy (18 dic 2026) y lo que todavía no hace. Nada aquí debe
> presentarse como si ya existiera.

## En una frase

**Atalaya FEN convierte los avisos oficiales de SENAMHI en una respuesta
clara: qué está pasando, dónde y qué hacer, con la fuente siempre a la vista.**

Alternativa más corta para una diapositiva:

> La información oficial del Fenómeno El Niño, ordenada para decidir.

## El problema

Durante un evento El Niño costero la información existe, pero llega dispersa y
en lenguaje técnico:

- Los avisos de SENAMHI vienen en varias familias (hidrología, lluvia de las
  próximas 24 horas, activación de quebradas, meteorología) y son cientos de
  registros.
- Cada institución comunica por su lado: SENAMHI, ENFEN, INDECI, gobiernos
  regionales, prensa.
- El ciudadano necesita tres respuestas simples: **¿hay alerta?, ¿me toca?,
  ¿qué hago?** y suele encontrar titulares, no respuestas.

No afirmamos cuántas personas se ven afectadas ni cuánto dinero se pierde: esas
cifras tendrían que venir de una fuente oficial y aún no están integradas.

## La solución (lo que ya funciona)

1. **Alerta primero.** La página abre con el nivel más alto publicado hoy y un
   titular en lenguaje llano. El botón **"¿Qué hacer?"** muestra las
   recomendaciones textuales de SENAMHI.
2. **Mapa de avisos.** Zonas y puntos coloreados según el nivel publicado,
   con detalle de solo texto al tocar: nivel, dónde, qué pasa, qué hacer y
   fecha.
3. **Dónde está pasando.** Resumen de alcance, tarjetas calmas por lugar,
   provincias y distritos desplegables, y "Avisos por tipo".
4. **Infografía para compartir.** Genera un PNG de 1080 × 1350 por tema y
   ámbito (nacional o departamento), listo para redes, con la fuente y la
   fecha de consulta.
5. **Lluvia de referencia.** Pronóstico de Open-Meteo (marcado como **no
   oficial**), con buscador de ciudad/distrito o ubicación del navegador.
6. **Capa satelital experimental.** Máscara de agua derivada de Sentinel-1
   sobre Piura, claramente rotulada como no oficial y no disponible como
   alerta.

## Por qué confiar

Estos son compromisos de diseño, no eslóganes:

- **No creamos ni reclasificamos alertas.** Mostramos el nivel tal como lo
  publica SENAMHI; el color solo acompaña al texto.
- **Cada dato tiene procedencia visible.** Fuente, licencia, fecha de consulta
  y coordenadas donde corresponde.
- **Separamos lo oficial de lo que no lo es.** SENAMHI (oficial), Open-Meteo
  (referencia), Sentinel-1 (experimental): nunca mezclados en la misma
  respuesta.
- **Si una fuente falla, se dice.** No se rellena con datos de demostración ni
  con valores inventados.
- **Sin cuentas ni rastreo.** La aplicación no pide registro para consultar.

## Para quién

| Audiencia | Qué obtiene |
| --- | --- |
| Ciudadanía de zonas afectadas | Qué está pasando y qué hacer, sin jerga |
| Periodistas y redes | Una infografía 1080 × 1350 lista para publicar |
| Defensa civil y municipios | Panorama por departamento, provincia y distrito |
| ONG y equipos de respuesta | Un punto de partida trazable hacia la fuente oficial |

## Qué lo diferencia

No es otra app del clima:

- No pronostica el tiempo: **ordena y traduce avisos oficiales**.
- No es un agregador de noticias: **trabaja con el WFS público de SENAMHI**.
- No es una red social: **genera una pieza visual** que se puede compartir.
- No es un portal más del Estado: **está pensado para decidir**, no para
  navegar expedientes.

## Estado real

- MVP local ejecutándose con Docker (`http://localhost:8081/`).
- Fuentes integradas: SENAMHI (avisos oficiales), Open-Meteo (lluvia de
  referencia) y Sentinel-1 RTC vía Planetary Computer (máscara experimental).
- Suite automatizada: 57 pruebas de API/ingesta y 24 pruebas web (18 dic 2026).
- Sin despliegue público, sin usuarios todavía y sin métricas de impacto.
- Siguiente: más fuentes oficiales (por ejemplo IMERG de lluvia y Copernicus
  óptico cuando haya credenciales), comparación histórica y despliegue.

## Demo en 3 minutos

Preparación: `docker compose up` y abrir `http://localhost:8081/`. Tener la
ventana del navegador limpia, tamaño escritorio. Plan B: si falla la red, los
avisos en caché pueden no estar; mostrar entonces los paneles de lluvia e
infografía y el estado del servicio en "Detalles técnicos".

| Tiempo | Qué hacer | Qué decir |
| --- | --- | --- |
| 0:00–0:20 | Portada | "Esto no es otra app del clima. Es la información oficial del Fenómeno El Niño ordenada para decidir." |
| 0:20–1:00 | Leer la alerta y abrir **"¿Qué hacer?"** | "Lo primero: qué tan grave está hoy, en lenguaje llano, y qué recomienda SENAMHI. No inventamos el nivel ni la recomendación." |
| 1:00–1:40 | Bajar al mapa, tocar una zona; luego `#zonas` | "Dónde está pasando, por nivel publicado, con provincias y distritos. El color acompaña al texto, no al revés." |
| 1:40–2:10 | En lluvia, buscar "Piura" o pulsar **"Usar mi ubicación"** | "La lluvia es una referencia aparte, de Open-Meteo, y lo dice. El punto de consulta es visible y se puede cambiar." |
| 2:10–2:40 | Infografía: elegir tema y ámbito, **Descargar PNG** | "En un clic sale una pieza de 1080 × 1350 con fuente y fecha, lista para redes." |
| 2:40–3:00 | Cerrar | "Sin cuentas, sin rastreo, todo trazable a su fuente. Está en MVP local y lo siguiente es desplegarlo y sumar más fuentes oficiales." |

Opcional si sobra tiempo: **Agua satelital** en el mapa, aclarando que es
experimental y no una alerta.

## Objeciones y respuestas

**¿Reemplaza a SENAMHI?**
No. SENAMHI es la fuente oficial. Atalaya ordena y traduce sus avisos; no genera
alertas.

**¿De dónde salen los datos?**
Del WFS público de SENAMHI para los avisos; Open-Meteo para lluvia de
referencia; Sentinel-1 para la máscara experimental. Cada panel muestra su
procedencia.

**¿Por qué confiar en tus colores?**
El color es un apoyo visual del nivel ya publicado. El texto del nivel siempre
está presente y no se reclasifica nada.

**¿Y si una fuente no responde?**
Se indica el error por familia o se muestra un estado vacío honesto. Nunca se
rellena con datos ficticios.

**¿Es gratis?**
No hay modelo de negocio definido todavía. Las fuentes usadas son abiertas y la
aplicación puede correr en infraestructura propia.

## Frases para usar (y para evitar)

Usar:

- "Avisos oficiales, ordenados para decidir."
- "No creamos alertas: las hacemos entendibles."
- "Cada dato, con su fuente."

Evitar:

- "Predicción con inteligencia artificial de El Niño".
- "Miles de usuarios" o "cobertura nacional en tiempo real".
- "La app oficial de El Niño".
- Cualquier cifra de daños o víctimas sin fuente integrada.
