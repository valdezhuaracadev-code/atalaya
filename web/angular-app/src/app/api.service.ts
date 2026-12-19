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

export interface RainDemoResponse {
  contrato: string;
  fuente: string;
  origen_datos: string;
  aviso: string;
  dias: RainDay[];
}

export interface ThresholdDemo {
  id: string;
  metric: string;
  operator: string;
  value: number;
  action_id: string;
  enabled: boolean;
}

export interface ActionDemo {
  id: string;
  label: string;
  severity: string;
}

export interface ThresholdDemoResponse {
  aviso: string;
  thresholds: ThresholdDemo[];
  actions: ActionDemo[];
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

  lluviaDemo() {
    return this.http.get<RainDemoResponse>('/api/fase2/lluvia/demo-10-dias');
  }

  umbralesDemo() {
    return this.http.get<ThresholdDemoResponse>('/api/fase2/umbrales');
  }

  chirpsWindows() {
    return this.http.get<ChirpsWindowsResponse>('/api/fase2/chirps/ventanas');
  }

  chirpsEvaluation() {
    return this.http.get<ChirpsEvaluationResponse>('/api/fase2/chirps/evaluar');
  }
}
