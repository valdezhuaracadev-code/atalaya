import { Component, inject, signal } from '@angular/core';
import { ApiService, EstadoResponse, RainDemoResponse, ThresholdDemoResponse } from './api.service';

@Component({
  imports: [],
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App {
  protected readonly title = signal('Atalaya FEN');
  protected readonly api = inject(ApiService);
  protected readonly estado = signal<EstadoResponse | null>(null);
  protected readonly estadoError = signal(false);
  protected readonly lluvia = signal<RainDemoResponse | null>(null);
  protected readonly lluviaError = signal(false);
  protected readonly umbrales = signal<ThresholdDemoResponse | null>(null);
  protected readonly umbralesError = signal(false);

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
