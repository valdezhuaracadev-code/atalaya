import { AfterViewInit, Component, inject, signal } from '@angular/core';
import { ApiService, ChirpsEvaluationResponse, ChirpsWindowsResponse, EstadoResponse, RainDemoResponse, ThresholdDemoResponse } from './api.service';
import * as maplibregl from 'maplibre-gl';

@Component({
  imports: [],
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App implements AfterViewInit {
  protected readonly title = signal('Atalaya FEN');
  protected readonly api = inject(ApiService);
  protected readonly estado = signal<EstadoResponse | null>(null);
  protected readonly estadoError = signal(false);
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

  constructor() {
    this.api.estado().subscribe({
      next: (value) => this.estado.set(value),
      error: () => this.estadoError.set(true),
    });
    this.api.lluviaDemo().subscribe({
      next: (value) => this.lluvia.set(value),
      error: () => this.lluviaError.set(true),
    });
    this.api.umbralesDemo().subscribe({
      next: (value) => this.umbrales.set(value),
      error: () => this.umbralesError.set(true),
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

  protected barX(index: number): number {
    return 32 + index * 48;
  }

  protected barHeight(value: number): number {
    return Math.max(0, Math.min(120, value * 12));
  }

  protected barY(value: number): number {
    return 140 - this.barHeight(value);
  }

  protected shortDate(value: string): string {
    return value.slice(5);
  }
}
