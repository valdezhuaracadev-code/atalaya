import { Component, OnDestroy, computed, inject, signal } from '@angular/core';
import { DomSanitizer, SafeUrl } from '@angular/platform-browser';
import { ApiService, InfografiaOpcionesResponse } from './api.service';

@Component({
  selector: 'app-infografia-panel',
  templateUrl: './infografia-panel.html',
  styleUrl: './infografia-panel.css',
})
export class InfografiaPanel implements OnDestroy {
  private readonly api = inject(ApiService);
  private readonly sanitizer = inject(DomSanitizer);

  protected readonly opciones = signal<InfografiaOpcionesResponse | null>(null);
  protected readonly errorOpciones = signal(false);
  protected readonly tema = signal('todos');
  protected readonly ambito = signal('nacional');
  protected readonly generando = signal(false);
  protected readonly errorImagen = signal(false);
  protected readonly errorCompartir = signal(false);
  protected readonly imagenSegura = signal<SafeUrl | null>(null);
  protected readonly compartirDisponible =
    typeof navigator !== 'undefined' && typeof navigator.share === 'function';

  private readonly archivo = signal('atalaya-fen.png');
  private blob: Blob | null = null;
  private objectUrl: string | null = null;
  private solicitud = 0;

  constructor() {
    this.api.infografiaOpciones().subscribe({
      next: (opciones) => {
        this.opciones.set(opciones);
        this.tema.set(opciones.sugerido?.tema ?? 'todos');
        this.ambito.set(opciones.sugerido?.ambito ?? 'nacional');
        this.generar();
      },
      error: () => this.errorOpciones.set(true),
    });
  }

  protected readonly temaActual = computed(() => {
    const actual = this.opciones()?.temas.find((item) => item.id === this.tema());
    return actual?.etiqueta ?? this.tema();
  });

  protected readonly ambitoActual = computed(() => {
    const actual = this.opciones()?.ambitos.find((item) => item.id === this.ambito());
    return actual?.etiqueta ?? this.ambito();
  });

  protected readonly descripcionImagen = computed(
    () =>
      `Infografía de Atalaya FEN: ${this.temaActual()}, ámbito ${this.ambitoActual()}. ` +
      'Avisos oficiales de SENAMHI agrupados por nivel publicado.',
  );

  protected cambiarTema(event: Event): void {
    this.tema.set((event.target as HTMLSelectElement).value);
    this.generar();
  }

  protected cambiarAmbito(event: Event): void {
    this.ambito.set((event.target as HTMLSelectElement).value);
    this.generar();
  }

  protected generar(): void {
    const tema = this.tema();
    const ambito = this.ambito();
    const solicitud = ++this.solicitud;
    this.generando.set(true);
    this.errorImagen.set(false);
    this.errorCompartir.set(false);
    this.api.infografia(tema, ambito).subscribe({
      next: (blob) => {
        if (solicitud !== this.solicitud) return;
        this.limpiarUrl();
        this.blob = blob;
        this.objectUrl = URL.createObjectURL(blob);
        this.imagenSegura.set(this.sanitizer.bypassSecurityTrustUrl(this.objectUrl));
        this.archivo.set(`atalaya-fen-${tema}-${ambito.toLowerCase().replace(/\s+/g, '-')}.png`);
        this.generando.set(false);
      },
      error: () => {
        if (solicitud !== this.solicitud) return;
        this.limpiarUrl();
        this.errorImagen.set(true);
        this.generando.set(false);
      },
    });
  }

  protected descargar(): void {
    if (!this.objectUrl) return;
    const enlace = document.createElement('a');
    enlace.href = this.objectUrl;
    enlace.download = this.archivo();
    enlace.rel = 'noopener';
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
  }

  protected async compartir(): Promise<void> {
    if (!this.blob) return;
    this.errorCompartir.set(false);
    const file = new File([this.blob], this.archivo(), { type: 'image/png' });
    const datos: ShareData = {
      title: `Atalaya FEN · ${this.temaActual()}`,
      text:
        `Avisos oficiales vigentes de SENAMHI: ${this.temaActual()} (${this.ambitoActual()}). ` +
        'Infografía de Atalaya FEN.',
    };
    try {
      if (typeof navigator.canShare === 'function' && navigator.canShare({ files: [file] })) {
        await navigator.share({ ...datos, files: [file] });
      } else if (typeof navigator.share === 'function') {
        await navigator.share(datos);
      }
    } catch (error) {
      if ((error as DOMException | undefined)?.name !== 'AbortError') {
        this.errorCompartir.set(true);
      }
    }
  }

  ngOnDestroy(): void {
    this.solicitud += 1;
    this.limpiarUrl();
  }

  private limpiarUrl(): void {
    if (this.objectUrl) {
      URL.revokeObjectURL(this.objectUrl);
      this.objectUrl = null;
    }
    this.blob = null;
    this.imagenSegura.set(null);
  }
}
