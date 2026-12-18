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

@Component({
  selector: 'app-root',
  imports: [SituacionPanel, MapaPanel, ZonasPanel, InfografiaPanel, LluviaPanel],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  private readonly api = inject(ApiService);
  protected readonly title = signal('Atalaya FEN');
  protected readonly estado = signal<EstadoResponse | null>(null);
  protected readonly estadoError = signal(false);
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
