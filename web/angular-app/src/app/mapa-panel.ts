import { Component, ElementRef, OnDestroy, afterNextRender, computed, effect, input, output, signal, viewChild } from '@angular/core';
import type {
  FilterSpecification,
  GeoJSONSource,
  GeoJSONSourceSpecification,
  Map as MapLibreMap,
  MapLayerMouseEvent,
  StyleSpecification,
} from 'maplibre-gl';
import { AguaSatelitalResponse, AvisosSenamhiResponse } from './api.service';
import { fechaLegible } from './formato';
import { colorNivel, etiquetaNivel, nivelRango } from './niveles';

/**
 * Mapa base: teselas ráster de OpenStreetMap, sin clave de API.
 * Solo es cartografía de contexto; no representa datos FEN.
 */
const ESTILO_BASE_OSM: StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: 'raster',
      tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
      tileSize: 256,
      maxzoom: 19,
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    },
  },
  layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
};

/** Vista inicial: Perú. */
const VISTA_INICIAL = { center: [-75.5, -9.5] as [number, number], zoom: 5 };

const RANGOS_MAPA = [4, 3, 2, 1] as const;

interface LeyendaNivel {
  rango: number;
  etiqueta: string;
  color: string;
  total: number;
}

type Punto = [number, number];

/** Distancia ortodrómica en kilómetros (haversine). */
function distanciaKm(a: Punto, b: Punto): number {
  const radioTierra = 6371;
  const rad = Math.PI / 180;
  const dLat = (b[1] - a[1]) * rad;
  const dLon = (b[0] - a[0]) * rad;
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(a[1] * rad) * Math.cos(b[1] * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * radioTierra * Math.asin(Math.sqrt(h));
}

@Component({
  selector: 'app-mapa-panel',
  templateUrl: './mapa-panel.html',
  styleUrl: './mapa-panel.css',
})
export class MapaPanel implements OnDestroy {
  private readonly contenedorMapa = viewChild.required<ElementRef<HTMLDivElement>>('mapContainer');
  readonly avisos = input<AvisosSenamhiResponse | null>(null);
  readonly agua = input<AguaSatelitalResponse | null>(null);
  readonly aguaVisible = input(false);
  readonly aguaCargando = input(false);
  readonly aguaError = input(false);
  readonly alternarAgua = output<void>();
  protected readonly cargando = signal(true);
  protected readonly error = signal(false);
  protected readonly mapaListo = signal(false);
  protected readonly medicionActiva = signal(false);
  protected readonly distanciaTotalKm = signal(0);
  protected readonly puntosMedidos = signal(0);
  protected readonly fechaLegible = fechaLegible;

  /** Leyenda agrupada por nivel de severidad del aviso, no por familia. */
  protected readonly leyenda = computed<LeyendaNivel[]>(() => {
    const conteo = new Map<number, number>();
    for (const familia of this.avisos()?.familias ?? []) {
      for (const aviso of familia.avisos) {
        if (!aviso.geometry) continue;
        const rango = nivelRango(aviso.nivel);
        conteo.set(rango, (conteo.get(rango) ?? 0) + 1);
      }
    }
    const rangos = [...RANGOS_MAPA, 0].filter((rango) => (conteo.get(rango) ?? 0) > 0);
    return rangos.map((rango) => ({
      rango,
      etiqueta:
        rango === 0
          ? 'Sin nivel'
          : rango >= 4
            ? `${etiquetaNivel(`Nivel ${rango}`)} · el más alto`
            : etiquetaNivel(`Nivel ${rango}`),
      color: colorNivel(rango),
      total: conteo.get(rango) ?? 0,
    }));
  });

  protected readonly sinRespuesta = computed(() =>
    (this.avisos()?.familias ?? []).some((familia) => familia.estado !== 'ok'),
  );

  private mapa: MapLibreMap | null = null;
  private maplibre: typeof import('maplibre-gl') | null = null;
  private observador: IntersectionObserver | null = null;
  private puntos: Punto[] = [];
  private capasAvisos: string[] = [];
  private capasAgua: string[] = [];
  private aguaEncuadrada = false;
  private avisosListenersRegistrados = false;

  constructor() {
    afterNextRender(() => this.prepararCargaDiferida());
    // Al haber mapa y avisos oficiales, se muestran sin pasos extra.
    effect(() => {
      const listo = this.mapaListo();
      const datos = this.avisos();
      if (!listo || !datos || !this.mapa) return;
      this.mostrarAvisosSenamhi(datos);
    });
    // La máscara satelital es opcional: se dibuja solo si se pidió.
    effect(() => {
      const listo = this.mapaListo();
      const datos = this.agua();
      const visible = this.aguaVisible();
      if (!listo || !this.mapa) return;
      if (datos) {
        this.mostrarAgua(datos);
        if (visible) this.encuadrarAgua(datos);
      }
      this.aplicarVisibilidadAgua(visible);
    });
  }

  ngOnDestroy(): void {
    this.observador?.disconnect();
    this.mapa?.remove();
  }

  protected centrarPeru(): void {
    this.mapa?.jumpTo({ center: VISTA_INICIAL.center, zoom: VISTA_INICIAL.zoom });
  }

  protected alternarMedicion(): void {
    const activa = !this.medicionActiva();
    this.medicionActiva.set(activa);
    this.mapa?.getCanvas().style.setProperty('cursor', activa ? 'crosshair' : '');
    if (!activa) this.limpiarMedicion();
  }

  protected limpiarMedicion(): void {
    this.puntos = [];
    this.distanciaTotalKm.set(0);
    this.puntosMedidos.set(0);
    const fuente = this.mapa?.getSource('medicion') as GeoJSONSource | undefined;
    fuente?.setData(this.coleccionMedicion());
  }

  protected pedirAlternarAgua(): void {
    this.alternarAgua.emit();
  }

  /** Dibuja la máscara de agua satelital debajo de las capas de avisos. */
  private mostrarAgua(datos: AguaSatelitalResponse): void {
    const mapa = this.mapa;
    if (!mapa) return;
    const coleccion = datos.geometria as unknown as GeoJSONSourceSpecification['data'];
    const fuente = mapa.getSource('sentinel1-agua') as GeoJSONSource | undefined;
    if (fuente) {
      fuente.setData(coleccion);
      return;
    }
    mapa.addSource('sentinel1-agua', { type: 'geojson', data: coleccion });
    const antesDe = this.capasAvisos.find((id) => mapa.getLayer(id));
    mapa.addLayer(
      {
        id: 'sentinel1-agua-fill',
        type: 'fill',
        source: 'sentinel1-agua',
        paint: { 'fill-color': '#0ea5e9', 'fill-opacity': 0.42 },
      },
      antesDe,
    );
    mapa.addLayer(
      {
        id: 'sentinel1-agua-line',
        type: 'line',
        source: 'sentinel1-agua',
        paint: { 'line-color': '#0369a1', 'line-width': 0.8 },
      },
      antesDe,
    );
    this.capasAgua = ['sentinel1-agua-fill', 'sentinel1-agua-line'];
  }

  private aplicarVisibilidadAgua(visible: boolean): void {
    for (const capa of this.capasAgua) {
      if (this.mapa?.getLayer(capa)) {
        this.mapa.setLayoutProperty(capa, 'visibility', visible ? 'visible' : 'none');
      }
    }
  }

  /** La primera vez que se activa, lleva el mapa a la ventana de la máscara. */
  private encuadrarAgua(datos: AguaSatelitalResponse): void {
    const mapa = this.mapa;
    const [oeste, sur, este, norte] = datos.procedencia.ventana_bbox ?? [];
    if (!mapa || this.aguaEncuadrada || [oeste, sur, este, norte].some((v) => !Number.isFinite(v))) {
      return;
    }
    this.aguaEncuadrada = true;
    mapa.fitBounds(
      [
        [oeste, sur],
        [este, norte],
      ],
      { padding: 30, maxZoom: 11, duration: 800 },
    );
  }

  private mostrarAvisosSenamhi(datos: AvisosSenamhiResponse): void {
    const mapa = this.mapa;
    if (!mapa) return;
    const datosGeoJson = this.comoDatosGeoJson(this.aplanarAvisos(datos));
    const fuenteExistente = mapa.getSource('senamhi-avisos') as GeoJSONSource | undefined;
    if (fuenteExistente) {
      fuenteExistente.setData(datosGeoJson);
      return;
    }
    mapa.addSource('senamhi-avisos', { type: 'geojson', data: datosGeoJson });

    const filtroPoligono = (rango: number): FilterSpecification => [
      'all',
      ['in', ['geometry-type'], ['literal', ['Polygon', 'MultiPolygon']]],
      ['==', ['get', 'rango'], rango],
    ];
    const filtroPunto = (rango: number): FilterSpecification => [
      'all',
      ['==', ['geometry-type'], 'Point'],
      ['==', ['get', 'rango'], rango],
    ];

    // Primero todos los rellenos, luego contornos y puntos, para que los
    // contornos no queden tapados por rellenos de otro nivel.
    for (const rango of RANGOS_MAPA) {
      const color = colorNivel(rango);
      mapa.addLayer({
        id: `senamhi-fill-${rango}`,
        type: 'fill',
        source: 'senamhi-avisos',
        filter: filtroPoligono(rango),
        paint: { 'fill-color': color, 'fill-opacity': 0.28 },
      });
      this.capasAvisos.push(`senamhi-fill-${rango}`);
    }
    for (const rango of RANGOS_MAPA) {
      const color = colorNivel(rango);
      mapa.addLayer({
        id: `senamhi-line-${rango}`,
        type: 'line',
        source: 'senamhi-avisos',
        filter: filtroPoligono(rango),
        paint: { 'line-color': color, 'line-width': 1.4 },
      });
      this.capasAvisos.push(`senamhi-line-${rango}`);
    }
    for (const rango of RANGOS_MAPA) {
      const color = colorNivel(rango);
      mapa.addLayer({
        id: `senamhi-point-${rango}`,
        type: 'circle',
        source: 'senamhi-avisos',
        filter: filtroPunto(rango),
        paint: {
          'circle-radius': 7,
          'circle-color': color,
          'circle-opacity': 0.92,
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': 2,
        },
      });
      this.capasAvisos.push(`senamhi-point-${rango}`);
    }
    this.registrarListenersAvisos();
  }

  private aplanarAvisos(datos: AvisosSenamhiResponse): {
    type: 'FeatureCollection';
    features: object[];
  } {
    const features: object[] = [];
    for (const familia of datos.familias) {
      for (const aviso of familia.avisos) {
        if (!aviso.geometry) continue;
        features.push({
          type: 'Feature',
          geometry: aviso.geometry,
          properties: {
            rango: nivelRango(aviso.nivel),
            nivel: aviso.nivel,
            titulo: aviso.titulo,
            ubicacion: aviso.ubicacion || 'Varias zonas del país',
            detalle: aviso.detalle,
            recomendacion: aviso.recomendacion,
            fecha: aviso.fecha,
          },
        });
      }
    }
    return { type: 'FeatureCollection', features };
  }

  private prepararCargaDiferida(): void {
    const contenedor = this.contenedorMapa().nativeElement;
    if (typeof IntersectionObserver === 'undefined') {
      this.cargando.set(false);
      return;
    }
    this.observador = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          this.observador?.disconnect();
          this.observador = null;
          void this.iniciarMapa(contenedor);
        }
      },
      { rootMargin: '200px 0px' },
    );
    this.observador.observe(contenedor);
  }

  private async iniciarMapa(contenedor: HTMLDivElement): Promise<void> {
    try {
      const maplibre = await import('maplibre-gl');
      this.maplibre = maplibre;
      // El worker se sirve como activo estático (public/maplibre) porque el
      // bundler no emite el worker interno de MapLibre junto al chunk diferido.
      maplibre.setWorkerUrl('maplibre/maplibre-gl-worker.js');
      const mapa = new maplibre.Map({
        container: contenedor,
        style: ESTILO_BASE_OSM,
        center: VISTA_INICIAL.center,
        zoom: VISTA_INICIAL.zoom,
        minZoom: 3,
        maxZoom: 18,
        attributionControl: { compact: true },
      });
      this.mapa = mapa;
      mapa.addControl(new maplibre.NavigationControl({ showCompass: true }), 'top-right');
      mapa.addControl(new maplibre.ScaleControl({ unit: 'metric', maxWidth: 120 }), 'bottom-left');
      mapa.addControl(new maplibre.FullscreenControl(), 'top-right');
      mapa.on('click', (event) => this.agregarPunto([event.lngLat.lng, event.lngLat.lat]));
      mapa.getCanvas().addEventListener('keydown', (event) => {
        if (event.key !== 'Enter' || !this.medicionActiva() || !this.mapa) return;
        event.preventDefault();
        const centro = this.mapa.getCenter();
        this.agregarPunto([centro.lng, centro.lat]);
      });
      const ocultarCarga = () => {
        this.cargando.set(false);
        this.mapaListo.set(true);
      };
      mapa.on('load', ocultarCarga);
      mapa.on('idle', ocultarCarga);
    } catch {
      this.cargando.set(false);
      this.error.set(true);
    }
  }

  private agregarPunto(punto: Punto): void {
    if (!this.medicionActiva() || !this.mapa) return;
    const anterior = this.puntos.at(-1);
    this.puntos.push(punto);
    this.distanciaTotalKm.set(
      this.distanciaTotalKm() + (anterior ? distanciaKm(anterior, punto) : 0),
    );
    this.puntosMedidos.set(this.puntos.length);
    const fuente = this.mapa.getSource('medicion') as GeoJSONSource | undefined;
    if (fuente) {
      fuente.setData(this.coleccionMedicion());
      return;
    }
    this.mapa.addSource('medicion', { type: 'geojson', data: this.coleccionMedicion() });
    this.mapa.addLayer({
      id: 'medicion-linea',
      type: 'line',
      source: 'medicion',
      filter: ['==', ['geometry-type'], 'LineString'],
      paint: { 'line-color': '#0b5f73', 'line-width': 2.5, 'line-dasharray': [2, 1.5] },
    });
    this.mapa.addLayer({
      id: 'medicion-puntos',
      type: 'circle',
      source: 'medicion',
      filter: ['==', ['geometry-type'], 'Point'],
      paint: {
        'circle-radius': 5,
        'circle-color': '#ffffff',
        'circle-stroke-color': '#0b5f73',
        'circle-stroke-width': 2,
      },
    });
  }

  private coleccionMedicion(): GeoJSONSourceSpecification['data'] {
    const features: object[] = [];
    if (this.puntos.length > 1) {
      features.push({
        type: 'Feature',
        properties: {},
        geometry: { type: 'LineString', coordinates: this.puntos },
      });
    }
    this.puntos.forEach((punto, indice) => {
      features.push({
        type: 'Feature',
        properties: { indice: indice + 1 },
        geometry: { type: 'Point', coordinates: punto },
      });
    });
    return this.comoDatosGeoJson({ type: 'FeatureCollection', features });
  }

  private registrarListenersAvisos(): void {
    const mapa = this.mapa;
    if (!mapa || this.avisosListenersRegistrados) return;
    this.avisosListenersRegistrados = true;
    for (const capa of this.capasAvisos) {
      mapa.on('click', capa, (event) => this.abrirPopupAviso(event));
      mapa.on('mouseenter', capa, () => {
        if (!this.medicionActiva()) mapa.getCanvas().style.setProperty('cursor', 'pointer');
      });
      mapa.on('mouseleave', capa, () => {
        if (!this.medicionActiva()) mapa.getCanvas().style.setProperty('cursor', '');
      });
    }
  }

  private abrirPopupAviso(event: MapLayerMouseEvent): void {
    const feature = event.features?.[0];
    const maplibre = this.maplibre;
    const mapa = this.mapa;
    if (!feature || !maplibre || !mapa || this.medicionActiva()) return;
    const props = (feature.properties ?? {}) as Record<string, unknown>;
    // El contenido externo se inserta solo como texto: nunca como HTML.
    const contenido = document.createElement('div');
    contenido.className = 'aviso-popup';
    const titulo = document.createElement('strong');
    titulo.textContent = String(props['titulo'] ?? 'Aviso de SENAMHI');
    contenido.append(titulo);
    const campos: Array<[string, string]> = [
      ['Nivel', 'nivel'],
      ['Dónde', 'ubicacion'],
      ['Qué está pasando', 'detalle'],
      ['Qué hacer', 'recomendacion'],
      ['Emitido', 'fecha'],
    ];
    for (const [etiqueta, campo] of campos) {
      const valor = props[campo];
      if (valor === undefined || valor === null || valor === '') continue;
      const parrafo = document.createElement('p');
      const texto = campo === 'fecha' ? fechaLegible(String(valor)) : String(valor);
      parrafo.textContent = `${etiqueta}: ${texto}`;
      contenido.append(parrafo);
    }
    const fuente = document.createElement('p');
    fuente.className = 'aviso-fuente';
    fuente.textContent = 'Aviso oficial de SENAMHI · Atalaya no lo crea ni lo reclasifica';
    contenido.append(fuente);
    const coordenadas =
      feature.geometry.type === 'Point'
        ? (feature.geometry as { coordinates: [number, number] }).coordinates
        : mapa.getCenter();
    new maplibre.Popup({ offset: 12 }).setLngLat(coordenadas).setDOMContent(contenido).addTo(mapa);
  }

  private comoDatosGeoJson(valor: unknown): GeoJSONSourceSpecification['data'] {
    return valor as GeoJSONSourceSpecification['data'];
  }
}
