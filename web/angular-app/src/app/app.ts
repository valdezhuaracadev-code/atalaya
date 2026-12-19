<<<<<<< HEAD
import { AfterViewInit, Component, inject, signal } from '@angular/core';
import { ApiService, ChirpsEvaluationResponse, ChirpsWindowsResponse, EstadoResponse, RainDemoResponse, ThresholdDemoResponse } from './api.service';
import * as maplibregl from 'maplibre-gl';
=======
import { Component, inject, signal } from '@angular/core';
import {
  AguaSatelitalResponse,
  ApiService,
  AvisosSenamhiResponse,
  EstadoResponse,
  RainRealResponse,
} from './api.service';
import { InfografiaPanel } from './infografia-panel';
import { ConsultaLluvia, LluviaPanel } from './lluvia-panel';
import { MapaPanel } from './mapa-panel';
import { SituacionPanel } from './situacion-panel';
import { ZonasPanel } from './zonas-panel';
>>>>>>> 4738dfdb298fc43863ae47f35e8d8f9100de8394

@Component({
  selector: 'app-root',
  imports: [SituacionPanel, MapaPanel, ZonasPanel, InfografiaPanel, LluviaPanel],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
<<<<<<< HEAD
export class App implements AfterViewInit {
=======
export class App {
  private readonly api = inject(ApiService);
>>>>>>> 4738dfdb298fc43863ae47f35e8d8f9100de8394
  protected readonly title = signal('Atalaya FEN');
  protected readonly estado = signal<EstadoResponse | null>(null);
  protected readonly estadoError = signal(false);
<<<<<<< HEAD
  protected readonly lluvia = signal<RainDemoResponse | null>(null);
  protected readonly lluviaError = signal(false);
  protected readonly umbrales = signal<ThresholdDemoResponse | null>(null);
  protected readonly umbralesError = signal(false);
  protected readonly chirps = signal<ChirpsWindowsResponse | null>(null);
  protected readonly chirpsError = signal(false);
  protected readonly chirpsEvaluation = signal<ChirpsEvaluationResponse | null>(null);
  protected readonly mapError = signal(false);
  protected readonly noaaWindow = signal<'24h' | '72h' | '10d'>('24h');
  private noaaMap?: maplibregl.Map;
=======
  protected readonly avisos = signal<AvisosSenamhiResponse | null>(null);
  protected readonly avisosError = signal(false);
  protected readonly lluviaReal = signal<RainRealResponse | null>(null);
  protected readonly lluviaRealError = signal(false);
  protected readonly lluviaCargando = signal(false);
  protected readonly lluviaConsultaError = signal<string | null>(null);
  protected readonly aguaSatelital = signal<AguaSatelitalResponse | null>(null);
  protected readonly aguaVisible = signal(false);
  protected readonly aguaCargando = signal(false);
  protected readonly aguaError = signal(false);
>>>>>>> 4738dfdb298fc43863ae47f35e8d8f9100de8394

  constructor() {
    this.api.estado().subscribe({
      next: (value) => this.estado.set(value),
      error: () => this.estadoError.set(true),
    });
    this.api.senamhiAvisos().subscribe({
      next: (value) => this.avisos.set(value),
      error: () => this.avisosError.set(true),
    });
    this.api.lluviaReal().subscribe({
      next: (value) => this.lluviaReal.set(value),
      error: () => this.lluviaRealError.set(true),
    });
    this.api.chirpsWindows().subscribe({
      next: (value) => this.chirps.set(value),
      error: () => this.chirpsError.set(true),
    });
    this.api.chirpsEvaluation().subscribe({
      next: (value) => this.chirpsEvaluation.set(value),
      error: () => this.chirpsError.set(true),
    });
  }

  ngAfterViewInit(): void {
    const container = document.getElementById('noaa-map');
    if (!container) return;

    try {
      maplibregl.setWorkerUrl('/assets/maplibre-gl-worker.js');
      this.noaaMap = new maplibregl.Map({
        container,
        style: {
          version: 8,
          sources: {},
          layers: [],
        },
        center: [-75, -10],
        zoom: 4,
      });

      this.noaaMap.on('load', () => {
        this.noaaMap?.addSource('noaa-oisst', {
          type: 'raster',
          tiles: [
            '/raster/tiles/WebMercatorQuad/{z}/{x}/{y}.png'
              + '?url=/data/cogs/noaa-windows/noaa-sst-24h.cog.tif'
              + '&rescale=-2,35'
              + '&colormap_name=turbo',
          ],
          tileSize: 256,
          attribution: 'NOAA OISST (internacional)',
        });
        this.noaaMap?.addLayer({
          id: 'noaa-oisst',
          type: 'raster',
          source: 'noaa-oisst',
          paint: { 'raster-opacity': 0.72 },
        });
      });
    } catch {
      this.mapError.set(true);
    }
  }

  protected setNoaaWindow(value: string): void {
    if (value !== '24h' && value !== '72h' && value !== '10d') return;
    this.noaaWindow.set(value);
    const source = this.noaaMap?.getSource('noaa-oisst') as maplibregl.RasterTileSource | undefined;
    source?.setTiles([
      '/raster/tiles/WebMercatorQuad/{z}/{x}/{y}.png'
        + `?url=/data/cogs/noaa-windows/noaa-sst-${value}.cog.tif`
        + '&rescale=-2,35'
        + '&colormap_name=turbo',
    ]);
  }

  protected consultarLluvia(pedido: ConsultaLluvia): void {
    this.lluviaCargando.set(true);
    this.lluviaConsultaError.set(null);
    this.api.lluviaPunto(pedido).subscribe({
      next: (value) => {
        this.lluviaReal.set(value);
        this.lluviaRealError.set(false);
        this.lluviaCargando.set(false);
      },
      error: () => {
        this.lluviaConsultaError.set('No pudimos consultar ese lugar. Intenta de nuevo.');
        this.lluviaCargando.set(false);
      },
    });
  }

  /** La máscara satelital es pesada: se descarga solo al activarla por primera vez. */
  protected alternarAguaSatelital(): void {
    if (this.aguaVisible()) {
      this.aguaVisible.set(false);
      return;
    }
    this.aguaVisible.set(true);
    if (this.aguaSatelital()) return;
    this.aguaCargando.set(true);
    this.aguaError.set(false);
    this.api.aguaSatelital().subscribe({
      next: (value) => {
        this.aguaSatelital.set(value);
        this.aguaCargando.set(false);
      },
      error: () => {
        this.aguaError.set(true);
        this.aguaCargando.set(false);
        this.aguaVisible.set(false);
      },
    });
  }
}
