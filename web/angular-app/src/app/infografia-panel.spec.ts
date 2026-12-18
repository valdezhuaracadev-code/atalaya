import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { InfografiaOpcionesResponse } from './api.service';
import { InfografiaPanel } from './infografia-panel';

describe('InfografiaPanel', () => {
  const opciones: InfografiaOpcionesResponse = {
    procedencia: {
      fuente: 'SENAMHI',
      oficial: true,
      consultado_en: '2026-12-18T14:00:00+00:00',
    },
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

  let objectUrlCreada: string | undefined;
  const objetoUrlOriginal = URL.createObjectURL;
  const revocarUrlOriginal = URL.revokeObjectURL;

  beforeEach(async () => {
    objectUrlCreada = undefined;
    URL.createObjectURL = () => {
      objectUrlCreada = 'blob:infografia-demo';
      return objectUrlCreada;
    };
    URL.revokeObjectURL = () => undefined;
    await TestBed.configureTestingModule({
      imports: [InfografiaPanel],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  afterEach(() => {
    URL.createObjectURL = objetoUrlOriginal;
    URL.revokeObjectURL = revocarUrlOriginal;
  });

  function peticionImagen(http: HttpTestingController, tema?: string, ambito?: string) {
    return http.expectOne(
      (req) =>
        req.url === '/api/fase1/senamhi/infografia' &&
        (tema === undefined || req.params.get('tema') === tema) &&
        (ambito === undefined || req.params.get('ambito') === ambito),
    );
  }

  it('genera la infografía sugerida y muestra descarga y opciones con conteos', () => {
    const fixture = TestBed.createComponent(InfografiaPanel);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    const compiled = fixture.nativeElement as HTMLElement;

    expect(compiled.textContent).toContain('Cargando opciones');
    http.expectOne('/api/fase1/senamhi/infografia/opciones').flush(opciones);
    fixture.detectChanges();
    expect(compiled.querySelector('.infografia-vista')?.textContent).toContain('Generando');

    peticionImagen(http, 'lluvia', 'nacional').flush(new Blob(['png'], { type: 'image/png' }));
    fixture.detectChanges();

    const imagen = compiled.querySelector('.infografia-vista img') as HTMLImageElement;
    expect(imagen).toBeTruthy();
    expect(imagen.getAttribute('src')).toBe('blob:infografia-demo');
    expect(imagen.getAttribute('alt')).toContain('Lluvia y quebradas');
    expect(imagen.getAttribute('alt')).toContain('Nacional');
    expect(objectUrlCreada).toBe('blob:infografia-demo');

    const descargar = compiled.querySelector('.infografia-btn.primario') as HTMLButtonElement;
    expect(descargar.disabled).toBe(false);
    expect(descargar.textContent).toContain('Descargar PNG');

    const selects = [...compiled.querySelectorAll('select')];
    expect(selects.length).toBe(2);
    expect(compiled.textContent).toContain('Calor (0)');
    expect(compiled.textContent).toContain('Piura');
    const opcionCalor = [...selects[0].options].find((opcion) => opcion.value === 'calor');
    expect(opcionCalor?.textContent).toContain('Calor (0)');
    expect(compiled.textContent).toContain('no crea ni reclasifica alertas');
  });

  it('regenera al cambiar tema y ámbito y descarta respuestas viejas', () => {
    const fixture = TestBed.createComponent(InfografiaPanel);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/fase1/senamhi/infografia/opciones').flush(opciones);
    peticionImagen(http).flush(new Blob(['png'], { type: 'image/png' }));
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const [temaSelect, ambitoSelect] = [...compiled.querySelectorAll('select')];

    temaSelect.value = 'calor';
    temaSelect.dispatchEvent(new Event('change'));
    const primera = peticionImagen(http, 'calor', 'nacional');
    ambitoSelect.value = 'PIURA';
    ambitoSelect.dispatchEvent(new Event('change'));
    const segunda = peticionImagen(http, 'calor', 'PIURA');

    segunda.flush(new Blob(['png'], { type: 'image/png' }));
    primera.flush(new Blob(['vieja'], { type: 'image/png' }));
    fixture.detectChanges();

    const imagen = compiled.querySelector('.infografia-vista img') as HTMLImageElement;
    expect(imagen.getAttribute('alt')).toContain('Calor');
    expect(imagen.getAttribute('alt')).toContain('Piura');
  });

  it('muestra un aviso de error si falla la generación', () => {
    const fixture = TestBed.createComponent(InfografiaPanel);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/fase1/senamhi/infografia/opciones').flush(opciones);
    peticionImagen(http, 'lluvia', 'nacional').flush(new Blob(['png'], { type: 'image/png' }));
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    const [temaSelect] = [...compiled.querySelectorAll('select')];

    temaSelect.value = 'rios';
    temaSelect.dispatchEvent(new Event('change'));
    peticionImagen(http, 'rios', 'nacional').error(new ProgressEvent('error'));
    fixture.detectChanges();

    expect(compiled.querySelector('.infografia-vista img')).toBeNull();
    expect(compiled.querySelector('[role="alert"]')?.textContent).toContain(
      'No se pudo generar la infografía',
    );
    expect((compiled.querySelector('.infografia-btn.primario') as HTMLButtonElement).disabled).toBe(
      true,
    );
  });
});
