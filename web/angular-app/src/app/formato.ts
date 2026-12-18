/** Formato legible de fechas para público general (hora de Perú). */

function parsear(valor: string): Date | null {
  const soloFecha = valor.match(/^\d{4}-\d{2}-\d{2}/)?.[0];
  if (!soloFecha) return null;
  const tieneHora = /T\d{2}:\d{2}/.test(valor);
  const fecha = new Date(tieneHora ? valor : `${soloFecha}T12:00:00Z`);
  return Number.isNaN(fecha.getTime()) ? null : fecha;
}

export function fechaLegible(valor: string): string {
  const fecha = parsear(valor);
  if (!fecha) return valor;
  const tieneHora = /T\d{2}:\d{2}/.test(valor);
  try {
    return new Intl.DateTimeFormat('es-PE', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      ...(tieneHora
        ? { hour: '2-digit', minute: '2-digit', timeZone: 'America/Lima' }
        : { timeZone: 'UTC' }),
    }).format(fecha);
  } catch {
    return valor.slice(0, 10);
  }
}

export function fechaCorta(valor: string): string {
  const fecha = parsear(valor);
  if (!fecha) return valor;
  try {
    return new Intl.DateTimeFormat('es-PE', {
      day: 'numeric',
      month: 'short',
      timeZone: 'UTC',
    }).format(fecha);
  } catch {
    return valor.slice(5, 10);
  }
}

export function diaSemanaCorto(valor: string): string {
  const fecha = parsear(valor);
  if (!fecha) return '';
  try {
    return new Intl.DateTimeFormat('es-PE', {
      weekday: 'short',
      timeZone: 'UTC',
    })
      .format(fecha)
      .replace('.', '');
  } catch {
    return valor.slice(0, 10);
  }
}

export function coordenadasLegibles(latitud: number, longitud: number): string {
  if (!Number.isFinite(latitud) || !Number.isFinite(longitud)) return '';
  const lat = `${Math.abs(latitud).toFixed(3)}° ${latitud < 0 ? 'S' : 'N'}`;
  const lon = `${Math.abs(longitud).toFixed(3)}° ${longitud < 0 ? 'O' : 'E'}`;
  return `${lat}, ${lon}`;
}

export function fechaConsulta(valor: string): string {
  const fecha = new Date(valor);
  if (Number.isNaN(fecha.getTime())) return valor;
  try {
    return new Intl.DateTimeFormat('es-PE', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      timeZone: 'America/Lima',
    }).format(fecha);
  } catch {
    return valor;
  }
}
