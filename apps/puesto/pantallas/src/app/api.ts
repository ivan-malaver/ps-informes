import { Injectable, signal } from '@angular/core';

export const MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre',
  'Noviembre', 'Diciembre'];

/** Grupos de EPS con nombre para leer (el servidor usa la clave del perfil del puesto). */
export function nombreGrupo(grupo: string): string {
  return grupo === 'CONSOLIDADO' ? 'Consolidado' : grupo.replaceAll('_', ' ');
}

// Conexión con el servidor interno del puesto: un solo lugar para pedir datos, mostrar el mensaje del pie de página y
// saber si hay una petición en curso. Si el servidor responde con error, `pedir` devuelve null, deja en el pie el
// mensaje del servidor y guarda el cuerpo de la respuesta en `error` (por ejemplo, los resultados de reglas de un 409).
@Injectable({ providedIn: 'root' })
export class Api {
  readonly mensaje = signal('');
  readonly ocupado = signal(false);
  error: any = null;

  json(method: string, cuerpo: unknown): RequestInit {
    return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) };
  }

  /** Envía archivos en el campo `nombre` (multipart). El navegador pone el tipo de contenido. */
  archivos(nombre: string, archivos: Iterable<File>): RequestInit {
    const datos = new FormData();
    for (const a of archivos) datos.append(nombre, a);
    return { method: 'POST', body: datos };
  }

  async pedir<T>(url: string, opciones?: RequestInit): Promise<T | null> {
    this.ocupado.set(true);
    this.error = null;
    try {
      const r = await fetch(url, opciones);
      const datos = await r.json().catch(() => null);
      if (!r.ok) {
        this.error = datos;
        this.mensaje.set(datos?.detail ?? `Error del servidor interno (${r.status}). Revise registro.log en la carpeta de datos.`);
        return null;
      }
      return datos as T;
    } catch {
      this.mensaje.set('Error: no hubo respuesta del servidor interno.');
      return null;
    } finally {
      this.ocupado.set(false);
    }
  }
}
