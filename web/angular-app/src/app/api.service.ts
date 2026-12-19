import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';

export interface EstadoResponse {
  estado: string;
  motivo: string;
  aviso: string;
}

export interface SaludResponse {
  estado: string;
  servicio: string;
}

export interface RainDay {
  fecha: string;
  valor_mm: number;
  estado: string;
}

export interface RainForecast {
  contrato: string;
  fuente: string;
  origen_datos: string;
  aviso: string;
  dias: RainDay[];
}

export interface RainRealProcedencia {
  fuente: string;
  url_consulta: string;
  consultado_en: string;
  latitud: number;
  longitud: number;
  lugar?: string | null;
  zona_horaria: string;
  licencia: string;
  oficial: boolean;
}

export interface RainRealResponse {
  procedencia: RainRealProcedencia;
  pronostico: RainForecast;
}

export interface AguaSatelitalProcedencia {
  fuente: string;
  acceso: string;
  escena: string;
  fecha_escena: string;
  consultado_en: string;
  ventana_bbox: number[];
  crs_origen: string;
  resolucion_m: number;
  metodo: string;
  licencia: string;
  oficial: boolean;
  aviso: string;
}

export interface AguaSatelitalResponse {
  procedencia: AguaSatelitalProcedencia;
  geometria: {
    type: 'FeatureCollection';
    features: unknown[];
  };
}

export interface AvisoNormalizado {
  id: string;
  nivel: string;
  titulo: string;
  ubicacion: string;
  detalle: string;
  recomendacion: string;
  fecha: string;
  departamento: string;
  provincia: string;
  distrito: string;
  geometry: unknown;
}

export interface FamiliaAvisos {
  id: string;
  titulo: string;
  url_consulta: string;
  estado: string;
  total: number;
  niveles: Record<string, number>;
  avisos: AvisoNormalizado[];
}

export interface AvisosSenamhiResponse {
  procedencia: {
    fuente: string;
    oficial: boolean;
    consultado_en: string;
  };
  familias: FamiliaAvisos[];
}

export interface InfografiaTema {
  id: string;
  etiqueta: string;
  descripcion: string;
  total: number;
  max_rango: number;
}

export interface InfografiaAmbito {
  id: string;
  etiqueta: string;
  total: number;
}

export interface InfografiaOpcionesResponse {
  procedencia: {
    fuente: string;
    oficial: boolean;
    consultado_en: string;
  };
  temas: InfografiaTema[];
  ambitos: InfografiaAmbito[];
  sugerido: {
    tema: string;
    ambito: string;
  };
}

export interface ChirpsWindow {
  window: string;
  start: string;
  end: string;
  job_id: string;
  granules: string;
  sum_raw_values: string;
}

export interface ChirpsWindowsResponse {
  source: string;
  source_type: string;
  units: string;
  data: ChirpsWindow[];
  aviso: string;
}

export interface ChirpsEvaluation {
  rule_id: string;
  matched: boolean;
  action_id: string | null;
  actual_value: number | null;
  disposition: string;
}

export interface ChirpsEvaluationResponse {
  source: string;
  source_type: string;
  units: string;
  metrics: Record<string, number>;
  evaluations: ChirpsEvaluation[];
  aviso: string;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  estado() {
    return this.http.get<EstadoResponse>('/api/estado');
  }

  salud() {
    return this.http.get<SaludResponse>('/api/salud');
  }

  lluviaReal() {
    return this.http.get<RainRealResponse>('/api/fase2/lluvia/real');
  }

  lluviaPunto(pedido: { lat?: number; lon?: number; q?: string }) {
    const params: Record<string, string> = {};
    if (pedido.q) params['q'] = pedido.q;
    if (pedido.lat !== undefined) params['lat'] = String(pedido.lat);
    if (pedido.lon !== undefined) params['lon'] = String(pedido.lon);
    return this.http.get<RainRealResponse>('/api/fase2/lluvia/punto', { params });
  }

  aguaSatelital() {
    return this.http.get<AguaSatelitalResponse>('/api/fase2/satelite/sentinel1/agua');
  }

  senamhiAvisos() {
    return this.http.get<AvisosSenamhiResponse>('/api/fase1/senamhi/avisos');
  }

  infografiaOpciones() {
    return this.http.get<InfografiaOpcionesResponse>('/api/fase1/senamhi/infografia/opciones');
  }

  infografia(tema: string, ambito: string) {
    return this.http.get('/api/fase1/senamhi/infografia', {
      params: { tema, ambito },
      responseType: 'blob',
    });
  }

  chirpsWindows() {
    return this.http.get<ChirpsWindowsResponse>('/api/fase2/chirps/ventanas');
  }

  chirpsEvaluation() {
    return this.http.get<ChirpsEvaluationResponse>('/api/fase2/chirps/evaluar');
  }
}
