import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { App } from './app';

describe('App', () => {
  const rain = {
    contrato: 'lluvia-10-dias/v1',
    fuente: 'lluvia-local-fixture',
    origen_datos: 'fixture_sintetico_no_observado',
    aviso: 'Datos fabricados exclusivamente para probar el contrato.',
    dias: Array.from({ length: 10 }, (_, index) => ({
      fecha: `2026-01-${String(index + 1).padStart(2, '0')}`,
      valor_mm: 0,
      estado: 'fixture',
    })),
  };
  const thresholds = {
    aviso: 'Valores y acciones sintéticos.',
    thresholds: [{
      id: 'demo-lluvia-acumulada',
      metric: 'lluvia_acumulada_10_dias_mm',
      operator: 'gte',
      value: 9999,
      action_id: 'demo-revisar',
      enabled: true,
    }],
    actions: [{ id: 'demo-revisar', label: 'Revisar datos de demostración', severity: 'informativa' }],
  };

  function flushDemoRequests() {
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/fase2/lluvia/demo-10-dias').flush(rain);
    http.expectOne('/api/fase2/umbrales').flush(thresholds);
  }

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    })
      .compileComponents();
  });

  it('should create the app', () => {
    const fixture = TestBed.createComponent(App);
    TestBed.inject(HttpTestingController).expectOne('/api/estado').flush({
      estado: 'sin dato',
      motivo: 'Conector pendiente',
      aviso: 'Apoyo a la decisión',
    });
    flushDemoRequests();
    const app = fixture.componentInstance;
    expect(app).toBeTruthy();
  });

  it('should render title', async () => {
    const fixture = TestBed.createComponent(App);
    TestBed.inject(HttpTestingController).expectOne('/api/estado').flush({
      estado: 'sin dato',
      motivo: 'Conector pendiente',
      aviso: 'Apoyo a la decisión',
    });
    flushDemoRequests();
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('h1')?.textContent).toContain('Atalaya FEN');
  });

  it('renders demo and non-color risk labels', async () => {
    const fixture = TestBed.createComponent(App);
    TestBed.inject(HttpTestingController).expectOne('/api/estado').flush({
      estado: 'sin dato',
      motivo: 'Conector pendiente',
      aviso: 'Apoyo a la decisión',
    });
    flushDemoRequests();
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.textContent).toContain('Datos demostrativos');
    expect(compiled.textContent).toContain('Riesgo medio');
    expect(compiled.textContent).toContain('Riesgo alto');
  });

  it('renders the accessible synthetic rainfall and threshold demo', async () => {
    const fixture = TestBed.createComponent(App);
    TestBed.inject(HttpTestingController).expectOne('/api/estado').flush({
      estado: 'sin dato',
      motivo: 'Conector pendiente',
      aviso: 'Apoyo a la decisión',
    });
    flushDemoRequests();
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelectorAll('#lluvia tbody tr').length).toBe(10);
    expect(compiled.querySelector('#lluvia svg')).toBeTruthy();
    expect(compiled.textContent).toContain('Vigencia: no declarada');
    expect(compiled.textContent).toContain('Revisar datos de demostración');
  });
});
