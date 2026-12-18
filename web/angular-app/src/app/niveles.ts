export type Severidad = 'rojo' | 'naranja' | 'amarillo' | 'verde' | 'info';

/** Colores de apoyo visual por severidad. El texto del nivel siempre acompaña. */
export const COLOR_SEVERIDAD: Record<Severidad, string> = {
  rojo: '#b91c1c',
  naranja: '#c2410c',
  amarillo: '#ca8a04',
  verde: '#0e7490',
  info: '#64748b',
};

/** Rango 4 (más alto) a 0 (desconocido) según el texto publicado por SENAMHI. */
export function nivelRango(nivel: string): number {
  const numero = /nivel\s*(\d+)/i.exec(nivel);
  if (numero) return Math.min(4, Number(numero[1]));
  const texto = nivel.toUpperCase();
  if (texto.includes('ROJO')) return 4;
  if (texto.includes('NARANJA')) return 3;
  if (texto.includes('AMARILLO')) return 2;
  if (texto.includes('VERDE')) return 1;
  return 0;
}

export function severidadDeRango(rango: number): Severidad {
  if (rango >= 4) return 'rojo';
  if (rango === 3) return 'naranja';
  if (rango === 2) return 'amarillo';
  if (rango === 1) return 'verde';
  return 'info';
}

export function severidadNivel(nivel: string): Severidad {
  return severidadDeRango(nivelRango(nivel));
}

export function colorNivel(rango: number): string {
  return COLOR_SEVERIDAD[severidadDeRango(rango)] ?? COLOR_SEVERIDAD.info;
}

/** Texto legible del nivel, sin inventar categorías: p. ej. "Nivel 4" o "Amarillo". */
export function etiquetaNivel(nivel: string): string {
  const texto = nivel.trim();
  if (!texto || /^sin nivel$/i.test(texto)) return 'Sin nivel';
  return texto.charAt(0).toUpperCase() + texto.slice(1).toLowerCase();
}
