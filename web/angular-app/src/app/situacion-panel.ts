import { Component, ElementRef, computed, input, viewChild } from '@angular/core';
import { AvisosSenamhiResponse, FamiliaAvisos } from './api.service';
import { fechaConsulta } from './formato';
import { Severidad, etiquetaNivel, nivelRango, severidadDeRango } from './niveles';

interface AccionResumen {
  texto: string;
  contexto: string;
}

const SIN_DEPARTAMENTO = 'Varias zonas del país';

@Component({
  selector: 'app-situacion-panel',
  templateUrl: './situacion-panel.html',
  styleUrl: './situacion-panel.css',
})
export class SituacionPanel {
  private readonly dialogoQueHacer = viewChild<ElementRef<HTMLDialogElement>>('dialogoQueHacer');
  readonly avisos = input<AvisosSenamhiResponse | null>(null);
  readonly error = input(false);

  protected readonly fechaConsulta = fechaConsulta;

  private readonly familias = computed<FamiliaAvisos[]>(() => this.avisos()?.familias ?? []);

  protected readonly totalAvisos = computed(() =>
    this.familias().reduce((total, familia) => total + (familia.estado === 'ok' ? familia.total : 0), 0),
  );

  private readonly conteoZonas = computed(() => {
    const departamentos = new Set<string>();
    let sinDepartamento = 0;
    for (const familia of this.familias()) {
      for (const aviso of familia.avisos) {
        if (aviso.departamento) departamentos.add(aviso.departamento.toUpperCase());
        else sinDepartamento += 1;
      }
    }
    return { regiones: departamentos.size, sinDepartamento };
  });

  protected readonly titular = computed(() => {
    const datos = this.avisos();
    if (!datos) return '';
    const total = this.totalAvisos();
    if (total === 0) return 'No hay avisos oficiales activos en este momento';
    const ids = new Set(datos.familias.filter((f) => f.total > 0).map((f) => f.id));
    const quebradas = ids.has('activacion_quebradas') || ids.has('prono_quebradas');
    const hidro = ids.has('hidro');
    const meteo = ids.has('meteo');
    if (quebradas && hidro) return 'Quebradas y crecidas de ríos en alerta';
    if (quebradas) return 'Posible activación de quebradas en alerta';
    if (hidro) return 'Crecidas de ríos en alerta';
    if (meteo) return 'Avisos del tiempo activos';
    return total === 1 ? '1 aviso oficial activo' : `${total} avisos oficiales activos`;
  });

  protected readonly subtitular = computed(() => {
    const total = this.totalAvisos();
    if (total === 0) {
      return 'La ausencia de avisos no garantiza que no haya peligro. Sigue la información oficial.';
    }
    const avisos = total === 1 ? '1 aviso oficial' : `${total} avisos oficiales`;
    const { regiones, sinDepartamento } = this.conteoZonas();
    const etiquetaRegion = regiones === 1 ? 'región' : 'regiones';
    if (regiones > 0 && sinDepartamento > 0) {
      return `${avisos} · ${regiones} ${etiquetaRegion} y otras zonas`;
    }
    if (regiones > 0) return `${avisos} · ${regiones} ${etiquetaRegion}`;
    return `${avisos} en varias zonas del país`;
  });

  protected readonly resumenSeveridad = computed(() => {
    let rango = 0;
    let nivel = 'Sin nivel';
    for (const familia of this.familias()) {
      for (const aviso of familia.avisos) {
        const candidato = nivelRango(aviso.nivel);
        if (candidato > rango) {
          rango = candidato;
          nivel = aviso.nivel;
        }
      }
    }
    const etiqueta = etiquetaNivel(nivel);
    return {
      rango,
      severidad: severidadDeRango(rango) as Severidad,
      etiqueta: rango >= 4 ? `${etiqueta} · el nivel más alto` : etiqueta,
    };
  });

  protected readonly acciones = computed<AccionResumen[]>(() => {
    const grupos = new Map<
      string,
      { texto: string; rango: number; nivel: string; depts: Set<string>; cantidad: number }
    >();
    for (const familia of this.familias()) {
      for (const aviso of familia.avisos) {
        const texto = aviso.recomendacion.trim();
        if (!texto) continue;
        const rango = nivelRango(aviso.nivel);
        const existente = grupos.get(texto);
        if (existente) {
          existente.cantidad += 1;
          if (rango > existente.rango) {
            existente.rango = rango;
            existente.nivel = aviso.nivel;
          }
          if (aviso.departamento) existente.depts.add(aviso.departamento);
        } else {
          grupos.set(texto, {
            texto,
            rango,
            nivel: aviso.nivel,
            depts: new Set(aviso.departamento ? [aviso.departamento] : []),
            cantidad: 1,
          });
        }
      }
    }
    return [...grupos.values()]
      .sort((a, b) => b.rango - a.rango || b.cantidad - a.cantidad)
      .map((grupo) => ({
        texto: grupo.texto,
        contexto: `${etiquetaNivel(grupo.nivel)} · ${this.listaZonas([...grupo.depts])}`,
      }));
  });

  protected abrirQueHacer(): void {
    const dialogo = this.dialogoQueHacer()?.nativeElement;
    if (!dialogo) return;
    if (typeof dialogo.showModal === 'function') {
      try {
        dialogo.showModal();
        return;
      } catch {
        // Si el navegador no permite el diálogo modal, se muestra como bloque.
      }
    }
    dialogo.setAttribute('open', '');
  }

  protected cerrarQueHacer(): void {
    const dialogo = this.dialogoQueHacer()?.nativeElement;
    if (!dialogo) return;
    if (typeof dialogo.close === 'function') {
      try {
        dialogo.close();
      } catch {
        // Sin diálogo modal nativo: se quita el atributo open.
      }
    }
    dialogo.removeAttribute('open');
  }

  protected cerrarSiFondo(event: MouseEvent): void {
    if (event.target === event.currentTarget) this.cerrarQueHacer();
  }

  private listaZonas(departamentos: string[]): string {
    if (!departamentos.length) return SIN_DEPARTAMENTO;
    const nombres = departamentos.map((departamento) => this.nombreLugar(departamento));
    if (nombres.length === 1) return nombres[0];
    if (nombres.length <= 4) {
      return `${nombres.slice(0, -1).join(', ')} y ${nombres.at(-1)}`;
    }
    return `${nombres.slice(0, 3).join(', ')} y ${nombres.length - 3} regiones más`;
  }

  private nombreLugar(valor: string): string {
    const texto = valor.trim();
    if (!texto) return '';
    const acentos: Record<string, string> = {
      ANCASH: 'Áncash',
      APURIMAC: 'Apurímac',
      HUANUCO: 'Huánuco',
      JUNIN: 'Junín',
      'SAN MARTIN': 'San Martín',
    };
    const clave = texto.toUpperCase();
    if (acentos[clave]) return acentos[clave];
    return [...texto]
      .map((letra, indice) => {
        const anterior = indice > 0 ? texto[indice - 1] : ' ';
        return /[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]/.test(letra) && !/[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]/.test(anterior)
          ? letra.toUpperCase()
          : letra.toLowerCase();
      })
      .join('');
  }
}
