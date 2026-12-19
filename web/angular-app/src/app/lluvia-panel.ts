import { Component, computed, input, output, signal } from '@angular/core';
import { RainDay, RainRealResponse } from './api.service';
import {
  coordenadasLegibles,
  diaSemanaCorto,
  fechaConsulta,
  fechaCorta,
  fechaLegible,
} from './formato';

export interface ConsultaLluvia {
  q?: string;
  lat?: number;
  lon?: number;
}

@Component({
  selector: 'app-lluvia-panel',
  templateUrl: './lluvia-panel.html',
  styleUrl: './lluvia-panel.css',
})
export class LluviaPanel {
  readonly real = input<RainRealResponse | null>(null);
  readonly realError = input(false);
  readonly cargando = input(false);
  readonly consultaError = input<string | null>(null);

  /** Pide a la página consultar otro punto (por nombre o por coordenadas). */
  readonly consultar = output<ConsultaLluvia>();

  protected readonly consulta = signal('');
  protected readonly ubicacionError = signal<string | null>(null);

  protected readonly fechaCorta = fechaCorta;
  protected readonly fechaConsulta = fechaConsulta;
  protected readonly diaSemanaCorto = diaSemanaCorto;

  protected readonly dias = computed<RainDay[]>(() => this.real()?.pronostico.dias ?? []);

  protected readonly lugar = computed(() => this.real()?.procedencia.lugar?.trim() ?? '');

  protected readonly coordenadas = computed(() => {
    const procedencia = this.real()?.procedencia;
    return procedencia ? coordenadasLegibles(procedencia.latitud, procedencia.longitud) : '';
  });

  /** Nombre legible del punto consultado o, si no viene, sus coordenadas. */
  protected readonly punto = computed(() => this.lugar() || this.coordenadas());

  protected readonly maxDia = computed<RainDay | null>(() => {
    let maximo: RainDay | null = null;
    for (const dia of this.dias()) {
      if (!maximo || dia.valor_mm > maximo.valor_mm) maximo = dia;
    }
    return maximo;
  });

  protected readonly hayLluvia = computed(() => (this.maxDia()?.valor_mm ?? 0) > 0);

  protected readonly diasConLluvia = computed(
    () => this.dias().filter((dia) => dia.valor_mm > 0).length,
  );

  protected readonly acumulado = computed(
    () => Math.round(this.dias().reduce((suma, dia) => suma + dia.valor_mm, 0) * 100) / 100,
  );

  protected readonly resumen = computed(() => {
    const dias = this.dias();
    const maximo = this.maxDia();
    const donde = this.punto() || 'el punto de consulta';
    if (!dias.length) return '';
    if (!maximo || maximo.valor_mm <= 0) {
      return `El pronóstico de referencia no marca lluvia en ${donde} para los próximos días.`;
    }
    return `Se prevén lluvias de hasta ${maximo.valor_mm} mm el ${fechaLegible(maximo.fecha)} en ${donde}.`;
  });

  /** Altura de la barra (0–100 %) relativa al día de mayor lluvia prevista. */
  protected alturaBarra(dia: RainDay): number {
    const maximo = this.maxDia()?.valor_mm ?? 0;
    if (dia.valor_mm <= 0 || maximo <= 0) return 0;
    return Math.max(8, Math.round((dia.valor_mm / maximo) * 100));
  }

  protected actualizarConsulta(event: Event): void {
    this.consulta.set((event.target as HTMLInputElement).value);
  }

  protected enviarConsulta(event: Event): void {
    event.preventDefault();
    const q = this.consulta().trim();
    if (q.length < 2) return;
    this.ubicacionError.set(null);
    this.consultar.emit({ q });
  }

  protected usarMiUbicacion(): void {
    this.ubicacionError.set(null);
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      this.ubicacionError.set('Tu navegador no permite obtener la ubicación.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (posicion) =>
        this.consultar.emit({
          lat: posicion.coords.latitude,
          lon: posicion.coords.longitude,
        }),
      () =>
        this.ubicacionError.set(
          'No pudimos obtener tu ubicación. Puedes buscar tu ciudad o distrito.',
        ),
      { timeout: 10000 },
    );
  }
}
