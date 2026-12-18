import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { App } from './app';
import { AvisosSenamhiResponse } from './api.service';

describe('App', () => {
  const avisos: AvisosSenamhiResponse = {
    procedencia: {
      fuente: 'SENAMHI',
      oficial: true,
      consultado_en: '2026-12-18T14:00:00+00:00',
    },
    familias: [
      {
        id: 'hidro',
        titulo: 'Avisos hidrológicos',
        url_consulta: 'https://example.test/hidro',
        estado: 'ok',
        total: 1,
        niveles: { AMARILLO: 1 },
        avisos: [
          {
            id: 'h-1',
            nivel: 'AMARILLO',
            titulo: 'INCREMENTO DEL NIVEL DEL RÍO PACHITEA - ESTACIÓN PUERTO INCA',
            ubicacion: 'PUERTO INCA · PUERTO INCA · PUERTO INCA · HUÁNUCO',
            detalle: 'Probables condiciones que podrían afectar las actividades en el río.',
            recomendacion:
              'Se recomienda a la población tomar las precauciones correspondientes y evitar realizar actividades cercanas al río.',
            fecha: '2026-12-18T11:00:00Z',
            departamento: 'HUANUCO',
            provincia: 'PUERTO INCA',
            distrito: 'PUERTO INCA',
            geometry: { type: 'Point', coordinates: [-74.968, -9.384] },
          },
        ],
      },
      {
        id: 'prono_quebradas',
        titulo: 'Pronóstico de lluvia 24 h · posible activación de quebradas',
        url_consulta: 'https://example.test/prono',
        estado: 'ok',
        total: 1,
        niveles: { 'Nivel 2': 1 },
        avisos: [
          {
            id: 'p-1',
            nivel: 'Nivel 2',
            titulo: 'Pronóstico de lluvia 24 h · posible activación de quebradas',
            ubicacion: '',
            detalle: 'Ante el pronóstico de lluvias es probable la activación de quebradas.',
            recomendacion:
              'Estar atentos a la información oficial y seguir las instrucciones de las autoridades competentes.',
            fecha: '2026-12-17Z',
            departamento: '',
            provincia: '',
            distrito: '',
            geometry: { type: 'MultiPolygon', coordinates: [] },
          },
        ],
      },
      {
        id: 'activacion_quebradas',
        titulo: 'Aviso de activación de quebradas',
        url_consulta: 'https://example.test/activacion',
        estado: 'ok',
        total: 1,
        niveles: { 'Nivel 4': 1 },
        avisos: [
          {
            id: 'q-1',
            nivel: 'Nivel 4',
            titulo: 'Aviso de activación de quebradas',
            ubicacion: 'SICCHEZ · AYABACA · PIURA',
            detalle: 'Ante el pronóstico de lluvias es probable la activación de quebradas.',
            recomendacion:
              'Revisar procedimientos de emergencia. Evitar actividades en áreas expuestas al impacto de activación de quebradas.',
            fecha: '2026-12-17Z',
            departamento: 'PIURA',
            provincia: 'AYABACA',
            distrito: 'SICCHEZ',
            geometry: { type: 'MultiPolygon', coordinates: [] },
          },
        ],
      },
      {
        id: 'meteo',
        titulo: 'Avisos meteorológicos',
        url_consulta: 'https://example.test/meteo',
        estado: 'ok',
        total: 0,
        niveles: {},
        avisos: [],
      },
    ],
  };

  const rainReal = {
    procedencia: {
      fuente: 'Open-Meteo',
      url_consulta: 'https://api.open-meteo.com/v1/forecast',
      consultado_en: '2026-12-18T00:00:00+00:00',
      latitud: -12.056238,
      longitud: -77.06198,
      lugar: 'Lima, Perú',
      zona_horaria: 'America/Lima',
      licencia: 'CC BY 4.0',
      oficial: false,
    },
    pronostico: {
      contrato: 'lluvia-10-dias/v1',
      fuente: 'open-meteo',
      origen_datos: 'modelo_meteorologico_internacional_no_oficial',
      aviso: 'Consolidación de modelos meteorológicos internacionales; no es una alerta.',
      dias: Array.from({ length: 10 }, (_, index) => ({
        fecha: `2026-12-${String(index + 18).padStart(2, '0')}`,
        valor_mm: index === 0 ? 0.7 : 0,
        estado: 'modelo',
      })),
    },
  };

  const infografiaOpciones = {
    procedencia: { fuente: 'SENAMHI', oficial: true, consultado_en: '2026-12-18T14:00:00+00:00' },
    temas: [
      { id: 'todos', etiqueta: 'Todos los avisos', descripcion: 'Todos', total: 3, max_rango: 4 },
      { id: 'lluvia', etiqueta: 'Lluvia y quebradas', descripcion: 'Lluvia', total: 2, max_rango: 4 },
      { id: 'rios', etiqueta: 'Crecidas de ríos', descripcion: 'Ríos', total: 1, max_rango: 2 },
      { id: 'calor', etiqueta: 'Calor', descripcion: 'Calor', total: 0, max_rango: 0 },
    ],
    ambitos: [
      { id: 'nacional', etiqueta: 'Nacional', total: 3 },
      { id: 'PIURA', etiqueta: 'Piura', total: 1 },
      { id: 'HUANUCO', etiqueta: 'Huánuco', total: 1 },
    ],
    sugerido: { tema: 'lluvia', ambito: 'nacional' },
  };

  function flushRequests() {
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/estado').flush({
      estado: 'sin dato',
      motivo: 'Conector pendiente',
      aviso: 'Apoyo a la decisión',
    });
    http.expectOne('/api/fase1/senamhi/avisos').flush(avisos);
    http.expectOne('/api/fase2/lluvia/real').flush(rainReal);
    http.expectOne('/api/fase1/senamhi/infografia/opciones').flush(infografiaOpciones);
    http
      .expectOne(
        (req) =>
          req.url === '/api/fase1/senamhi/infografia' &&
          req.params.get('tema') === 'lluvia' &&
          req.params.get('ambito') === 'nacional',
      )
      .flush(new Blob(['png'], { type: 'image/png' }));
  }

  const createObjectUrlOriginal = URL.createObjectURL;
  const revokeObjectUrlOriginal = URL.revokeObjectURL;

  beforeEach(async () => {
    URL.createObjectURL = () => 'blob:atalaya-infografia-demo';
    URL.revokeObjectURL = () => undefined;
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  afterEach(() => {
    URL.createObjectURL = createObjectUrlOriginal;
    URL.revokeObjectURL = revokeObjectUrlOriginal;
  });

  it('should create the app', () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('should render title', async () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('h1')?.textContent).toContain('Atalaya FEN');
    expect(compiled.querySelector('.lema')?.textContent).toContain(
      'Avisos oficiales de SENAMHI, ordenados para decidir',
    );
    expect(compiled.querySelector('.confianza')?.textContent).toContain(
      'sin reclasificar',
    );
  });

  it('puts the alert first and the map immediately below on the first screen', async () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    await fixture.whenStable();
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const main = compiled.querySelector('main') as HTMLElement;
    const order = [...main.children].map((element) => element.tagName);
    expect(order.slice(0, 5)).toEqual([
      'APP-SITUACION-PANEL',
      'APP-MAPA-PANEL',
      'APP-ZONAS-PANEL',
      'APP-INFOGRAFIA-PANEL',
      'APP-LLUVIA-PANEL',
    ]);
    const situacion = compiled.querySelector('#situacion') as HTMLElement;
    expect(situacion.classList.contains('sev-rojo')).toBe(true);
    expect(situacion.textContent).toContain('Aviso oficial de SENAMHI');
    expect(situacion.textContent).toContain('Nivel 4 · el nivel más alto');
    expect(situacion.querySelector('h2')?.textContent).toContain(
      'Quebradas y crecidas de ríos en alerta',
    );
    expect(situacion.textContent).toContain('3 avisos oficiales');
    expect(situacion.textContent).toContain('2 regiones y otras zonas');

    const dialogo = situacion.querySelector('dialog.quehacer-dialog') as HTMLDialogElement;
    expect(dialogo).toBeTruthy();
    expect(dialogo.open).toBe(false);
    expect(dialogo.textContent).toContain('Recomendación de SENAMHI · Nivel 4 · Piura');
    expect(dialogo.textContent).toContain('Revisar procedimientos de emergencia');

    const boton = situacion.querySelector('.btn-quehacer') as HTMLButtonElement;
    expect(boton.textContent).toContain('¿Qué hacer?');
    boton.click();
    expect(dialogo.hasAttribute('open')).toBe(true);
    (dialogo.querySelector('.dialog-ok') as HTMLButtonElement).click();
    expect(dialogo.hasAttribute('open')).toBe(false);
  });

  it('lists alert zones as visual cards with severity color, provinces and districts', async () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    await fixture.whenStable();
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const zonasPanel = compiled.querySelector('#zonas') as HTMLElement;
    expect(zonasPanel.textContent).toContain('Dónde está pasando');
    expect(zonasPanel.querySelector('.zonas-resumen')?.textContent).toContain(
      '2 departamentos y varias zonas del país',
    );
    expect(zonasPanel.querySelectorAll('.zona').length).toBe(3);
    const zonaRoja = zonasPanel.querySelector('.zona.sev-rojo') as HTMLElement;
    expect(zonaRoja.querySelector('.zona-nivel')?.textContent).toContain('Nivel 4');
    expect(zonaRoja.querySelector('.zona-nombre')?.textContent).toContain('Piura');
    expect(zonaRoja.textContent).toContain('Ayabaca');
    expect(zonaRoja.textContent).toContain('1 distrito');
    expect(zonaRoja.textContent).toContain('Sicchez (1)');
    expect(zonaRoja.querySelector('.zona-detalle')?.textContent).toContain('Provincias:');
    expect((zonaRoja.querySelector('details.zona-mas') as HTMLDetailsElement).open).toBe(false);
    const zonaAmarilla = zonasPanel.querySelector('.zona.sev-amarillo') as HTMLElement;
    expect(zonaAmarilla.textContent).toContain('Huánuco');
    expect(zonaAmarilla.textContent).toContain('Amarillo');
    expect(zonasPanel.textContent).toContain('Avisos por tipo');
    expect(zonasPanel.textContent).toContain('sin departamento asignado');
    expect(zonasPanel.querySelectorAll('.familias-resumen li').length).toBe(4);
  });

  it('keeps full advisory detail collapsed and shows no demo data', async () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    await fixture.whenStable();
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const zonasPanel = compiled.querySelector('#zonas') as HTMLElement;
    const detalle = zonasPanel.querySelector('details.detalle-avisos') as HTMLDetailsElement;
    expect(detalle).toBeTruthy();
    expect(detalle.open).toBe(false);
    expect(detalle.textContent).toContain('INCREMENTO DEL NIVEL DEL RÍO PACHITEA');
    expect(compiled.textContent).toContain('no crea ni reclasifica alertas');
    expect(compiled.textContent).not.toContain('Datos demostrativos');
    expect(compiled.textContent).not.toContain('sintética');
    expect(compiled.textContent).not.toContain('Capa demo');
    expect(compiled.querySelector('#umbrales')).toBeNull();
    expect(compiled.querySelector('#activos')).toBeNull();
  });

  it('renders the Open-Meteo rainfall reference marked as non-official', async () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    await fixture.whenStable();
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const lluvia = compiled.querySelector('#lluvia') as HTMLElement;
    expect(lluvia.textContent).toContain('Open-Meteo');
    expect(lluvia.textContent).toContain('no oficial');
    expect(lluvia.textContent).toContain('hasta 0.7 mm');
    expect(lluvia.textContent).toContain('Lima, Perú');
    expect(lluvia.textContent).toContain('Sí, se prevén lluvias');
    expect(lluvia.textContent).toContain('1 de 10');
    expect(lluvia.textContent).toContain('días con lluvia');
    expect(lluvia.textContent).toContain('acumulado en 10 días');
    expect(lluvia.querySelector('.lluvia-svg .gota')).toBeTruthy();
    const dias = lluvia.querySelectorAll('.dias-lista li');
    expect(dias.length).toBe(10);
    expect(lluvia.querySelectorAll('.dias-lista li.dia-max').length).toBe(1);
    expect(lluvia.querySelector('.dias-lista li.dia-max')?.textContent).toContain('máximo');
    const barras = [...lluvia.querySelectorAll('.dia-barra')] as HTMLElement[];
    expect(barras[0].style.height).toBe('100%');
    expect(barras[4].style.height).toBe('0%');
  });

  it('answers that no rain is expected when all forecast days are zero', async () => {
    const fixture = TestBed.createComponent(App);
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/estado').flush({
      estado: 'sin dato',
      motivo: 'Conector pendiente',
      aviso: 'Apoyo a la decisión',
    });
    http.expectOne('/api/fase1/senamhi/avisos').flush(avisos);
    http.expectOne('/api/fase2/lluvia/real').flush({
      ...rainReal,
      pronostico: {
        ...rainReal.pronostico,
        dias: rainReal.pronostico.dias.map((dia) => ({ ...dia, valor_mm: 0 })),
      },
    });
    http.expectOne('/api/fase1/senamhi/infografia/opciones').flush(infografiaOpciones);
    http
      .expectOne(
        (req) =>
          req.url === '/api/fase1/senamhi/infografia' &&
          req.params.get('tema') === 'lluvia' &&
          req.params.get('ambito') === 'nacional',
      )
      .flush(new Blob(['png'], { type: 'image/png' }));
    await fixture.whenStable();
    fixture.detectChanges();
    const lluvia = (fixture.nativeElement as HTMLElement).querySelector('#lluvia') as HTMLElement;
    expect(lluvia.textContent).toContain('No se prevén lluvias');
    expect(lluvia.textContent).toContain('0 de 10');
    expect(lluvia.querySelector('.lluvia-hero-seca')).toBeTruthy();
    expect(lluvia.querySelectorAll('.dia-max').length).toBe(0);
  });

  it('consulta el pronóstico del lugar que se busca o de mi ubicación', async () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    await fixture.whenStable();
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const lluvia = compiled.querySelector('#lluvia') as HTMLElement;
    const http = TestBed.inject(HttpTestingController);

    const input = lluvia.querySelector('.lluvia-buscador-campo input') as HTMLInputElement;
    input.value = 'Piura';
    input.dispatchEvent(new Event('input'));
    (lluvia.querySelector('.lluvia-buscador-forma') as HTMLFormElement).dispatchEvent(
      new Event('submit'),
    );
    const busqueda = http.expectOne(
      (req) => req.url === '/api/fase2/lluvia/punto' && req.params.get('q') === 'Piura',
    );
    fixture.detectChanges();
    expect(lluvia.textContent).toContain('Consultando el pronóstico de ese lugar');
    busqueda.flush({
      ...rainReal,
      procedencia: {
        ...rainReal.procedencia,
        latitud: -5.194,
        longitud: -80.632,
        lugar: 'Piura, Perú',
      },
    });
    await fixture.whenStable();
    fixture.detectChanges();
    expect(lluvia.textContent).toContain('Piura, Perú');
    expect(lluvia.textContent).toContain('punto de consulta');
  });

  it('downloads the satellite water mask only when toggled', async () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    await fixture.whenStable();
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const http = TestBed.inject(HttpTestingController);
    http.expectNone('/api/fase2/satelite/sentinel1/agua');

    const boton = [...compiled.querySelectorAll('.map-tools button')].find((b) =>
      b.textContent?.includes('Agua satelital'),
    ) as HTMLButtonElement;
    boton.click();
    fixture.detectChanges();
    const mascara = http.expectOne('/api/fase2/satelite/sentinel1/agua');
    mascara.flush({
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
    });
    await fixture.whenStable();
    fixture.detectChanges();
    const mapa = compiled.querySelector('#mapa') as HTMLElement;
    expect(mapa.textContent).toContain('Agua probable · Sentinel-1');
    expect(mapa.textContent).toContain('Máscara experimental, no oficial');
    expect(boton.getAttribute('aria-pressed')).toBe('true');
  });

  it('keeps technical details collapsed at the end of the page', async () => {
    const fixture = TestBed.createComponent(App);
    flushRequests();
    await fixture.whenStable();
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const detalles = compiled.querySelector('#detalles-tecnicos') as HTMLDetailsElement;
    expect(detalles).toBeTruthy();
    expect(detalles.open).toBe(false);
    expect(detalles.textContent).toContain('Estado del servicio');
    expect(detalles.textContent).toContain('SENAMHI');
  });
});
