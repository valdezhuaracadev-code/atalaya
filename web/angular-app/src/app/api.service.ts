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
}
