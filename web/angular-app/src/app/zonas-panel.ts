import { Component, computed, input } from '@angular/core';
import { AvisosSenamhiResponse, FamiliaAvisos } from './api.service';
import { fechaLegible } from './formato';
import { Severidad, etiquetaNivel, nivelRango, severidadDeRango } from './niveles';

interface ZonaResumen {
  nombre: string;
  cantidad: number;
  rango: number;
  severidad: Severidad;
  nivel: string;
  provincias: string[];
  provinciasResumen: string;
  distritos: string[];
  tipos: string;
  sinDepartamento: boolean;
}

interface FamiliaResumen {
  id: string;
  etiqueta: string;
  descripcion: string;
  total: number;
  estado: string;
}

const ETIQUETAS: Record<string, { etiqueta: string; descripcion: string }> = {
  hidro: { etiqueta: 'Crecida de ríos', descripcion: 'Avisos hidrológicos de SENAMHI' },
  prono_quebradas: {
    etiqueta: 'Lluvia de las próximas 24 h',
    descripcion: 'Posible activación de quebradas',
  },
  activacion_quebradas: {
    etiqueta: 'Quebradas en riesgo',
    descripcion: 'Aviso de activación de quebradas',
  },
  meteo: { etiqueta: 'Avisos del tiempo', descripcion: 'Avisos meteorológicos de SENAMHI' },
};

const DEPARTAMENTOS: Record<string, string> = {
  ANCASH: 'Áncash',
  APURIMAC: 'Apurímac',
  HUANUCO: 'Huánuco',
  JUNIN: 'Junín',
  'SAN MARTIN': 'San Martín',
};

const SIN_DEPARTAMENTO = 'Varias zonas del país';

@Component({
  selector: 'app-zonas-panel',
  templateUrl: './zonas-panel.html',
  styleUrl: './zonas-panel.css',
})
export class ZonasPanel {
  readonly avisos = input<AvisosSenamhiResponse | null>(null);
  readonly error = input(false);
  protected readonly fechaLegible = fechaLegible;

  private readonly familias = computed<FamiliaAvisos[]>(() => this.avisos()?.familias ?? []);

  protected readonly zonas = computed<ZonaResumen[]>(() => {
    const grupos = new Map<
      string,
      {
        rango: number;
        nivel: string;
        cantidad: number;
        provincias: Map<string, number>;
        distritos: Map<string, number>;
        familias: Set<string>;
      }
    >();

    for (const familia of this.familias()) {
      const tipo = ETIQUETAS[familia.id]?.etiqueta ?? familia.titulo;
      for (const aviso of familia.avisos) {
        const nombre = aviso.departamento ? this.nombreLugar(aviso.departamento) : SIN_DEPARTAMENTO;
        const rango = nivelRango(aviso.nivel);
        const grupo = grupos.get(nombre) ?? {
          rango: 0,
          nivel: 'Sin nivel',
          cantidad: 0,
          provincias: new Map<string, number>(),
          distritos: new Map<string, number>(),
          familias: new Set<string>(),
        };
        grupo.cantidad += 1;
        grupo.familias.add(tipo);
        if (rango > grupo.rango) {
          grupo.rango = rango;
          grupo.nivel = aviso.nivel;
        }
        if (aviso.provincia) {
          const provincia = this.nombreLugar(aviso.provincia);
          grupo.provincias.set(provincia, (grupo.provincias.get(provincia) ?? 0) + 1);
        }
        if (aviso.distrito) {
          const distrito = this.nombreLugar(aviso.distrito);
          grupo.distritos.set(distrito, (grupo.distritos.get(distrito) ?? 0) + 1);
        }
        grupos.set(nombre, grupo);
      }
    }

    return [...grupos.entries()]
      .map(([nombre, grupo]) => ({
        nombre,
        cantidad: grupo.cantidad,
        rango: grupo.rango,
        severidad: severidadDeRango(grupo.rango),
        nivel: etiquetaNivel(grupo.nivel),
        provincias: this.formatearLugares(grupo.provincias),
        provinciasResumen: this.resumenLugares(grupo.provincias),
        distritos: this.formatearLugares(grupo.distritos),
        tipos: [...grupo.familias].sort().join(' · '),
        sinDepartamento: nombre === SIN_DEPARTAMENTO,
      }))
      .sort((a, b) => b.rango - a.rango || b.cantidad - a.cantidad || a.nombre.localeCompare(b.nombre));
  });

  protected readonly resumenAlcance = computed(() => {
    const zonas = this.zonas();
    const departamentos = zonas.filter((zona) => !zona.sinDepartamento).length;
    const varias = zonas.some((zona) => zona.sinDepartamento);
    if (departamentos && varias) {
      return `Avisos oficiales vigentes en ${departamentos} ${departamentos === 1 ? 'departamento' : 'departamentos'} y varias zonas del país.`;
    }
    if (departamentos) {
      return `Avisos oficiales vigentes en ${departamentos} ${departamentos === 1 ? 'departamento' : 'departamentos'}.`;
    }
    if (varias) return 'Avisos oficiales vigentes en varias zonas del país.';
    return '';
  });

  protected readonly familiasResumen = computed<FamiliaResumen[]>(() => {
    const items = this.familias().map((familia) => {
      const meta = ETIQUETAS[familia.id] ?? {
        etiqueta: familia.titulo,
        descripcion: 'Avisos oficiales de SENAMHI',
      };
      return {
        id: familia.id,
        etiqueta: meta.etiqueta,
        descripcion: meta.descripcion,
        total: familia.total,
        estado: familia.estado,
      };
    });
    const activas = items
      .filter((item) => item.estado === 'ok' && item.total > 0)
      .sort((a, b) => b.total - a.total);
    const resto = items.filter((item) => !(item.estado === 'ok' && item.total > 0));
    return [...activas, ...resto];
  });

  protected readonly familiasConAvisos = computed(() =>
    this.familias().filter((familia) => familia.avisos.length > 0),
  );

  protected nivelClase(nivel: string): string {
    const rango = nivelRango(nivel);
    if (rango >= 4) return 'nivel-rojo';
    if (rango === 3) return 'nivel-naranja';
    if (rango === 2) return 'nivel-amarillo';
    return 'nivel-info';
  }

  protected gruposDepartamento(
    familia: FamiliaAvisos,
  ): Array<{ nombre: string; cantidad: number; niveles: string[] }> {
    const grupos = new Map<string, { niveles: Set<string>; cantidad: number }>();
    for (const aviso of familia.avisos) {
      const nombre = aviso.departamento ? this.nombreLugar(aviso.departamento) : SIN_DEPARTAMENTO;
      const grupo = grupos.get(nombre) ?? { niveles: new Set<string>(), cantidad: 0 };
      grupo.cantidad += 1;
      if (aviso.nivel) grupo.niveles.add(etiquetaNivel(aviso.nivel));
      grupos.set(nombre, grupo);
    }
    return [...grupos.entries()]
      .sort((a, b) => b[1].cantidad - a[1].cantidad)
      .map(([nombre, grupo]) => ({
        nombre,
        cantidad: grupo.cantidad,
        niveles: [...grupo.niveles].sort(
          (a, b) => nivelRango(b) - nivelRango(a) || a.localeCompare(b),
        ),
      }));
  }

  protected detallePrincipal(familia: FamiliaAvisos): string {
    return familia.avisos[0]?.detalle ?? '';
  }

  private nombreLugar(valor: string): string {
    const texto = valor.trim();
    if (!texto) return '';
    const clave = texto.toUpperCase();
    if (DEPARTAMENTOS[clave]) return DEPARTAMENTOS[clave];
    return [...texto]
      .map((letra, indice) => {
        const anterior = indice > 0 ? texto[indice - 1] : ' ';
        return /[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]/.test(letra) && !/[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]/.test(anterior)
          ? letra.toUpperCase()
          : letra.toLowerCase();
      })
      .join('');
  }

  private formatearLugares(mapa: Map<string, number>): string[] {
    return [...mapa.entries()]
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
      .map(([nombre, cantidad]) => `${nombre} (${cantidad})`);
  }

  private resumenLugares(mapa: Map<string, number>): string {
    const nombres = [...mapa.entries()]
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
      .map(([nombre]) => nombre);
    if (!nombres.length) return '';
    if (nombres.length <= 3) return nombres.join(', ');
    return `${nombres.slice(0, 3).join(', ')} y ${nombres.length - 3} más`;
  }
}
