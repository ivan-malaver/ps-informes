import { Component, signal } from '@angular/core';

interface Estado {
  version: string;
  django: string;
  compilacion: { compilacion?: string; fecha?: string; commit?: string; angular?: string };
  datos: string;
  datos_modo: string;
}

type Perfil = Record<string, string>;

const CAMPOS: { clave: string; etiqueta: string }[] = [
  { clave: 'nombre_puesto', etiqueta: 'Nombre del puesto' },
  { clave: 'codigo_habilitacion', etiqueta: 'Código de habilitación' },
  { clave: 'municipio', etiqueta: 'Municipio' },
  { clave: 'institucion', etiqueta: 'Institución' },
  { clave: 'responsable', etiqueta: 'Responsable de los formatos' },
  { clave: 'cargo_responsable', etiqueta: 'Cargo de la responsable' },
  { clave: 'jefe', etiqueta: 'Jefe o encargado' },
  { clave: 'cargo_jefe', etiqueta: 'Cargo de la jefe o encargado' },
];

// Etapa 0: comprueba pantallas, servidor interno, base local y Excel funcionando juntos.
@Component({
  selector: 'app-root',
  template: `
    <main>
      <h1>Asistente de Informes PS</h1>
      @if (estado(); as e) {
        <p class="info">
          Versión {{ e.version }} · Django {{ e.django }}
          @if (e.compilacion.fecha) { · Compilado {{ e.compilacion.fecha }} ({{ e.compilacion.commit }}) } @else { · {{ e.compilacion.compilacion }} }
        </p>
        <p class="info">Datos en: {{ e.datos }} ({{ e.datos_modo }})</p>
      } @else {
        <p class="info">Conectando…</p>
      }

      <h2>Mi puesto</h2>
      <form (submit)="guardar($event)">
        @for (c of campos; track c.clave) {
          <label>{{ c.etiqueta }}
            <input [name]="c.clave" [value]="perfil()[c.clave] ?? ''" (input)="cambiar(c.clave, $event)" />
          </label>
        }
        <button type="submit" [disabled]="ocupado()">Guardar</button>
        @if (perfil()['actualizado']) { <span class="info">Guardado: {{ perfil()['actualizado'] }}</span> }
      </form>

      <h2>Excel</h2>
      <button (click)="probarExcel()" [disabled]="ocupado()">Probar Excel</button>

      @if (mensaje()) {
        <p role="status">{{ mensaje() }}</p>
      }
    </main>
  `,
  styles: [`
    main { font-family: system-ui, sans-serif; max-width: 640px; margin: 32px auto; padding: 0 16px; }
    label { display: block; margin: 8px 0; }
    input { display: block; width: 100%; padding: 6px; font-size: 1rem; box-sizing: border-box; }
    button { font-size: 1rem; padding: 8px 16px; margin: 8px 8px 8px 0; }
    .info { color: #555; font-size: 0.9rem; }
  `],
})
export class App {
  protected readonly campos = CAMPOS;
  protected readonly estado = signal<Estado | null>(null);
  protected readonly perfil = signal<Perfil>({});
  protected readonly mensaje = signal('');
  protected readonly ocupado = signal(false);

  constructor() {
    this.pedir<Estado>('/api/estado').then(e => e && this.estado.set(e));
    this.pedir<Perfil>('/api/perfil').then(p => p && this.perfil.set(p));
  }

  protected cambiar(clave: string, evento: Event) {
    this.perfil.update(p => ({ ...p, [clave]: (evento.target as HTMLInputElement).value }));
  }

  async guardar(evento: Event) {
    evento.preventDefault();
    const { actualizado, ...datos } = this.perfil();
    const p = await this.pedir<Perfil>('/api/perfil', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(datos) });
    if (p) {
      this.perfil.set(p);
      this.mensaje.set('Datos del puesto guardados.');
    }
  }

  async probarExcel() {
    this.mensaje.set('Abriendo Excel…');
    const d = await this.pedir<{ archivo: string }>('/api/prueba-excel', { method: 'POST' });
    if (d) this.mensaje.set(`Excel funcionó. Archivo: ${d.archivo}`);
  }

  /** Llama al servidor interno; si falla, muestra el error real y devuelve null. */
  private async pedir<T>(url: string, opciones?: RequestInit): Promise<T | null> {
    this.ocupado.set(true);
    try {
      const r = await fetch(url, opciones);
      if (!r.ok) {
        this.mensaje.set(`Error del servidor interno (${r.status}). Revise registro.log en la carpeta de datos.`);
        return null;
      }
      return (await r.json()) as T;
    } catch {
      this.mensaje.set('Error: no hubo respuesta del servidor interno.');
      return null;
    } finally {
      this.ocupado.set(false);
    }
  }
}
