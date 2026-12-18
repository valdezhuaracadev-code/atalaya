import { TestBed } from '@angular/core/testing';
import { RainRealResponse } from './api.service';
import { ConsultaLluvia, LluviaPanel } from './lluvia-panel';

describe('LluviaPanel', () => {
  const pronostico: RainRealResponse = {
    procedencia: {
      fuente: 'Open-Meteo',
      url_consulta: 'https://api.open-meteo.com/v1/forecast',
      consultado_en: '2026-12-18T14:00:00+00:00',
      latitud: -12.056238,
      longitud: -77.06198,
      lugar: 'Lima, Perú',
      zona_horaria: 'America/Lima',
      licencia: 'CC BY 4.0 (Open-Meteo); requiere atribución a Open-Meteo.com',
      oficial: false,
    },
    pronostico: {
      contrato: 'lluvia-10-dias/v1',
      fuente: 'open-meteo',
      origen_datos: 'modelo_meteorologico_internacional_no_oficial',
      aviso: 'Consolidación de modelos meteorológicos internacionales; no es un dato oficial de SENAMHI ni una alerta.',
      dias: [
        { fecha: '2026-12-18', valor_mm: 0, estado: 'modelo' },
        { fecha: '2026-12-19', valor_mm: 2.4, estado: 'modelo' },
        { fecha: '2026-12-20', valor_mm: 1.2, estado: 'modelo' },
      ],
    },
  };

  async function crear(real: RainRealResponse | null, realError = false) {
    await TestBed.configureTestingModule({ imports: [LluviaPanel] }).compileComponents();
    const fixture = TestBed.createComponent(LluviaPanel);
    fixture.componentRef.setInput('real', real);
    fixture.componentRef.setInput('realError', realError);
    fixture.detectChanges();
    return fixture;
  }

  it('muestra la respuesta, cifras y barras proporcionales al máximo', async () => {
    const fixture = await crear(pronostico);
    const el = fixture.nativeElement as HTMLElement;
    expect(el.textContent).toContain('Sí, se prevén lluvias');
    expect(el.textContent).toContain('2 de 3');
    expect(el.textContent).toContain('Próximos 3 días');
    expect(el.textContent).toContain('3.6 mm');
    expect(el.textContent).toContain('2.4 mm');
    expect(el.textContent).toContain('Lima, Perú');
    expect(el.textContent).toContain('punto de consulta');
    expect(el.querySelector('.lluvia-lugar strong')?.textContent).toContain('Lima, Perú');
    expect(el.querySelector('.lluvia-lugar svg')).toBeTruthy();
    expect(el.textContent).not.toContain('lluvia-hero-seca');
    expect(el.querySelector('.lluvia-hero-seca')).toBeNull();
    const barras = [...el.querySelectorAll('.dia-barra')] as HTMLElement[];
    expect(barras.map((barra) => barra.style.height)).toEqual(['0%', '100%', '50%']);
    expect(el.querySelector('.dia-max')?.textContent).toContain('19 dic');
    expect(el.querySelector('.lluvia-svg .gota')).toBeTruthy();
  });

  it('si no viene el nombre del lugar muestra las coordenadas del punto', async () => {
    const sinLugar: RainRealResponse = {
      ...pronostico,
      procedencia: { ...pronostico.procedencia, lugar: null },
    };
    const fixture = await crear(sinLugar);
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('.lluvia-lugar strong')?.textContent).toContain(
      '12.056° S, 77.062° O',
    );
    expect(el.textContent).toContain('en 12.056° S, 77.062° O');
  });

  it('indica que no se prevén lluvias cuando todos los días son cero', async () => {
    const seco: RainRealResponse = {
      ...pronostico,
      pronostico: {
        ...pronostico.pronostico,
        dias: pronostico.pronostico.dias.map((dia) => ({ ...dia, valor_mm: 0 })),
      },
    };
    const fixture = await crear(seco);
    const el = fixture.nativeElement as HTMLElement;
    expect(el.textContent).toContain('No se prevén lluvias');
    expect(el.textContent).toContain('0 de 3');
    expect(el.querySelector('.lluvia-hero-seca')).toBeTruthy();
    expect(el.querySelector('.dia-max')).toBeNull();
  });

  it('muestra carga y error sin inventar pronóstico', async () => {
    const cargando = await crear(null);
    expect((cargando.nativeElement as HTMLElement).textContent).toContain(
      'Consultando el pronóstico de lluvia',
    );
    TestBed.resetTestingModule();
    const fallo = await crear(null, true);
    expect((fallo.nativeElement as HTMLElement).textContent).toContain(
      'No hay pronóstico de lluvia disponible',
    );
  });

  it('emite la búsqueda de otro lugar y muestra el estado de consulta', async () => {
    const fixture = await crear(pronostico);
    const pedidos: ConsultaLluvia[] = [];
    fixture.componentInstance.consultar.subscribe((pedido) => pedidos.push(pedido));
    const el = fixture.nativeElement as HTMLElement;
    const input = el.querySelector('.lluvia-buscador-campo input') as HTMLInputElement;
    input.value = '  Piura ';
    input.dispatchEvent(new Event('input'));
    (el.querySelector('.lluvia-buscador-forma') as HTMLFormElement).dispatchEvent(
      new Event('submit'),
    );
    expect(pedidos).toEqual([{ q: 'Piura' }]);

    fixture.componentRef.setInput('cargando', true);
    fixture.componentRef.setInput('consultaError', null);
    fixture.detectChanges();
    expect(el.textContent).toContain('Consultando el pronóstico de ese lugar');
    expect((el.querySelector('.lluvia-buscador-boton') as HTMLButtonElement).disabled).toBe(
      true,
    );
  });

  it('no busca con menos de dos letras y explica el error de consulta', async () => {
    const fixture = await crear(pronostico);
    const pedidos: ConsultaLluvia[] = [];
    fixture.componentInstance.consultar.subscribe((pedido) => pedidos.push(pedido));
    const el = fixture.nativeElement as HTMLElement;
    const input = el.querySelector('.lluvia-buscador-campo input') as HTMLInputElement;
    input.value = ' P ';
    input.dispatchEvent(new Event('input'));
    (el.querySelector('.lluvia-buscador-forma') as HTMLFormElement).dispatchEvent(
      new Event('submit'),
    );
    expect(pedidos).toEqual([]);

    fixture.componentRef.setInput('consultaError', 'No pudimos consultar ese lugar.');
    fixture.detectChanges();
    expect(el.querySelector('.lluvia-buscador-error')?.textContent).toContain(
      'No pudimos consultar ese lugar',
    );
  });

  it('emite las coordenadas del navegador al pedir mi ubicación', async () => {
    const original = Object.getOwnPropertyDescriptor(navigator, 'geolocation');
    Object.defineProperty(navigator, 'geolocation', {
      configurable: true,
      value: {
        getCurrentPosition: (ok: PositionCallback) =>
          ok({ coords: { latitude: -5.194, longitude: -80.632 } } as GeolocationPosition),
      },
    });
    try {
      const fixture = await crear(pronostico);
      const pedidos: ConsultaLluvia[] = [];
      fixture.componentInstance.consultar.subscribe((pedido) => pedidos.push(pedido));
      const el = fixture.nativeElement as HTMLElement;
      (el.querySelector('.lluvia-mi-ubicacion') as HTMLButtonElement).click();
      expect(pedidos).toEqual([{ lat: -5.194, lon: -80.632 }]);
    } finally {
      if (original) {
        Object.defineProperty(navigator, 'geolocation', original);
      } else {
        delete (navigator as unknown as { geolocation?: unknown }).geolocation;
      }
    }
  });
});
