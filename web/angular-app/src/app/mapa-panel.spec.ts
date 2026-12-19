import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { MapaPanel } from './mapa-panel';
import { AguaSatelitalResponse, AvisosSenamhiResponse } from './api.service';

describe('MapaPanel', () => {
  const avisos: AvisosSenamhiResponse = {
    procedencia: { fuente: 'SENAMHI', oficial: true, consultado_en: '2026-12-18T14:00:00Z' },
    familias: [
      {
        id: 'activacion_quebradas',
        titulo: 'Aviso de activación de quebradas',
        url_consulta: 'https://example.test/activacion',
        estado: 'ok',
        total: 2,
        niveles: { 'Nivel 4': 1, 'Nivel 3': 1 },
        avisos: [
          {
            id: 'q-4',
            nivel: 'Nivel 4',
            titulo: 'Aviso de activación de quebradas',
            ubicacion: 'SICCHEZ · AYABACA · PIURA',
            detalle: 'Riesgo alto.',
            recomendacion: 'Evitar actividades en áreas expuestas.',
            fecha: '2026-12-17Z',
            departamento: 'PIURA',
            provincia: 'AYABACA',
            distrito: 'SICCHEZ',
            geometry: { type: 'Point', coordinates: [-79.5, -4.9] },
          },
          {
            id: 'q-3',
            nivel: 'Nivel 3',
            titulo: 'Aviso de activación de quebradas',
            ubicacion: 'HUARAZ · ANCASH',
            detalle: 'Revisar procedimientos.',
            recomendacion: 'Estar atentos a la información oficial.',
            fecha: '2026-12-17Z',
            departamento: 'ANCASH',
            provincia: 'HUARAZ',
            distrito: 'HUARAZ',
            geometry: { type: 'Point', coordinates: [-77.5, -9.5] },
          },
        ],
      },
    ],
  };

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [MapaPanel],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  it('renders base map attribution without loading MapLibre eagerly', () => {
    const fixture = TestBed.createComponent(MapaPanel);
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.textContent).toContain('OpenStreetMap');
    expect(compiled.textContent).toContain('Avisos oficiales de SENAMHI');
    expect(compiled.textContent).toContain('Rojo = nivel más alto');
    expect(compiled.textContent).not.toContain('Capa demo');
    expect(compiled.querySelector('.map-canvas')).toBeTruthy();
    expect(compiled.textContent).not.toContain('undefined');
  });

  it('exposes disabled map tools until the map is ready', () => {
    const fixture = TestBed.createComponent(MapaPanel);
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const buttons = [...compiled.querySelectorAll('.map-tools button')] as HTMLButtonElement[];
    expect(buttons.length).toBe(3);
    expect(buttons[0].disabled).toBe(true);
    expect(buttons[1].disabled).toBe(true);
    const satelite = buttons[2];
    expect(satelite.textContent).toContain('Agua satelital');
    expect(satelite.disabled).toBe(false);
    expect(satelite.getAttribute('aria-pressed')).toBe('false');
    const medir = compiled.querySelector('.map-tools button[aria-pressed]');
    expect(medir?.getAttribute('aria-pressed')).toBe('false');
  });

  it('requests the satellite layer and shows its legend when active', () => {
    const fixture = TestBed.createComponent(MapaPanel);
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const boton = [...compiled.querySelectorAll('.map-tools button')].find((b) =>
      b.textContent?.includes('Agua satelital'),
    ) as HTMLButtonElement;
    let pedidos = 0;
    fixture.componentInstance.alternarAgua.subscribe(() => pedidos++);
    boton.click();
    expect(pedidos).toBe(1);

    const agua: AguaSatelitalResponse = {
      procedencia: {
        fuente: 'Sentinel-1 RTC (ESA/Copernicus; procesado por ASF/NASA)',
        acceso: 'Microsoft Planetary Computer (STAC abierto)',
        escena: 'S1C_IW_GRDH_1SDV_20261217T110121_rtc',
        fecha_escena: '2026-12-17T11:01:34Z',
        consultado_en: '2026-12-18T21:00:00Z',
        ventana_bbox: [-80.9, -5.5, -80.3, -4.8],
        crs_origen: 'EPSG:32717',
        resolucion_m: 37,
        metodo: 'Umbral experimental VV/VH',
        licencia: 'Sentinel-1: Copernicus (ESA)',
        oficial: false,
        aviso: 'Máscara experimental de agua.',
      },
      geometria: { type: 'FeatureCollection', features: [] },
    };
    fixture.componentRef.setInput('agua', agua);
    fixture.componentRef.setInput('aguaVisible', true);
    fixture.detectChanges();
    expect(compiled.textContent).toContain('Agua probable · Sentinel-1');
    expect(compiled.textContent).toContain('Máscara experimental, no oficial');
  });

  it('groups the map legend by severity level instead of family', () => {
    const fixture = TestBed.createComponent(MapaPanel);
    fixture.componentRef.setInput('avisos', avisos);
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const items = [...compiled.querySelectorAll('.leyenda li')].map((item) =>
      item.textContent?.replace(/\s+/g, ' ').trim(),
    );
    expect(items).toEqual(['Nivel 4 · el más alto · 1', 'Nivel 3 · 1']);
  });
});
