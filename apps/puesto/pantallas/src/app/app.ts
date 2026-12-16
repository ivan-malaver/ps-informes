import { Component, signal } from '@angular/core';

interface Estado {
  version: string;
  django: string;
  compilacion: { compilacion?: string; fecha?: string; commit?: string; angular?: string };
  datos: string;
  datos_modo: string;
}

interface Llave {
  existe: boolean;
  desbloqueada: boolean;
}

type Perfil = Partial<Record<string, string>>;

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

// Etapa 0.1: base cifrada (contraseña y clave de recuperación), perfil del puesto y prueba de Excel.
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
      }

      @if (recuperacion()) {
        <section class="aviso">
          <h2>Clave de recuperación</h2>
          <p>Si olvida la contraseña, esta clave es la <strong>única</strong> forma de abrir los datos. Se muestra solo esta vez.
             Anótela y entréguela al administrador del programa.</p>
          <p class="clave">{{ recuperacion() }}</p>
          <label class="marca">
            <input type="checkbox" [checked]="claveAnotada()" (change)="claveAnotada.set($any($event.target).checked)" />
            Ya anoté la clave de recuperación
          </label>
          <button (click)="recuperacion.set(''); claveAnotada.set(false)" [disabled]="!claveAnotada()">Continuar</button>
        </section>
      } @else if (llave(); as l) {
        @if (!l.existe) {
          <h2>Crear contraseña</h2>
          <p>Los datos del puesto se guardan cifrados. Cree una contraseña de al menos 10 caracteres.</p>
          <form (submit)="crearContrasena($event, nueva.value, confirmacion.value)">
            <label>Contraseña <input #nueva type="password" autocomplete="new-password" /></label>
            <label>Repita la contraseña <input #confirmacion type="password" autocomplete="new-password" /></label>
            <button type="submit" [disabled]="ocupado()">Crear</button>
          </form>
        } @else if (!l.desbloqueada) {
          <h2>Escriba la contraseña</h2>
          <form (submit)="abrir($event, secreto.value)">
            <label>{{ usarRecuperacion() ? 'Clave de recuperación' : 'Contraseña' }}
              <input #secreto [type]="usarRecuperacion() ? 'text' : 'password'" autocomplete="current-password" />
            </label>
            <button type="submit" [disabled]="ocupado()">Abrir</button>
            <!-- se vacía el campo: si no, la contraseña escrita quedaría visible al pasar a texto normal -->
            <button type="button" class="enlace" (click)="secreto.value = ''; usarRecuperacion.set(!usarRecuperacion())">
              {{ usarRecuperacion() ? 'Usar la contraseña' : 'Olvidé la contraseña: usar la clave de recuperación' }}
            </button>
          </form>
        } @else {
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

          <h2>Cambiar contraseña</h2>
          <form (submit)="cambiarContrasena($event, otra.value, otraConfirmacion.value)">
            <label>Nueva contraseña <input #otra type="password" autocomplete="new-password" /></label>
            <label>Repita la nueva contraseña <input #otraConfirmacion type="password" autocomplete="new-password" /></label>
            <button type="submit" [disabled]="ocupado()">Cambiar</button>
          </form>
        }
      } @else {
        <p class="info">Conectando…</p>
      }

      @if (mensaje()) {
        <p role="status">{{ mensaje() }}</p>
      }
    </main>
  `,
  styles: [`
    main { font-family: system-ui, sans-serif; max-width: 640px; margin: 32px auto; padding: 0 16px; }
    label { display: block; margin: 8px 0; }
    input:not([type=checkbox]) { display: block; width: 100%; padding: 6px; font-size: 1rem; box-sizing: border-box; }
    button { font-size: 1rem; padding: 8px 16px; margin: 8px 8px 8px 0; }
    .enlace { background: none; border: none; color: #0a58ca; text-decoration: underline; padding: 8px 0; cursor: pointer; }
    .info { color: #555; font-size: 0.9rem; }
    .aviso { border: 2px solid #b26a00; border-radius: 8px; padding: 8px 16px; background: #fff8e1; }
    .clave { font-family: Consolas, monospace; font-size: 1.4rem; letter-spacing: 1px; user-select: all; }
    .marca { display: flex; gap: 8px; align-items: center; }
  `],
})
export class App {
  protected readonly campos = CAMPOS;
  protected readonly estado = signal<Estado | null>(null);
  protected readonly llave = signal<Llave | null>(null);
  protected readonly perfil = signal<Perfil>({});
  protected readonly recuperacion = signal('');
  protected readonly claveAnotada = signal(false);
  protected readonly usarRecuperacion = signal(false);
  protected readonly mensaje = signal('');
  protected readonly ocupado = signal(false);

  constructor() {
    this.pedir<Estado>('/api/estado').then(e => e && this.estado.set(e));
    this.actualizarLlave();
  }

  private async actualizarLlave() {
    const l = await this.pedir<Llave>('/api/llave');
    if (!l) return;
    this.llave.set(l);
    if (l.desbloqueada) {
      const p = await this.pedir<Perfil>('/api/perfil');
      if (p) this.perfil.set(p);
    }
  }

  async crearContrasena(evento: Event, contrasena: string, confirmacion: string) {
    evento.preventDefault();
    if (contrasena !== confirmacion) {
      this.mensaje.set('Las dos contraseñas no coinciden.');
      return;
    }
    const r = await this.pedir<{ recuperacion: string }>('/api/llave/crear', this.json('POST', { contrasena }));
    if (r) {
      this.mensaje.set('');
      this.recuperacion.set(r.recuperacion);
      await this.actualizarLlave();
    }
  }

  async abrir(evento: Event, secreto: string) {
    evento.preventDefault();
    const cuerpo = this.usarRecuperacion() ? { recuperacion: secreto } : { contrasena: secreto };
    (evento.target as HTMLFormElement).reset();  // el secreto no se queda en pantalla, salga bien o mal
    if (await this.pedir('/api/llave/abrir', this.json('POST', cuerpo))) {
      this.mensaje.set('');
      await this.actualizarLlave();
    }
  }

  async cambiarContrasena(evento: Event, nueva: string, confirmacion: string) {
    evento.preventDefault();
    if (nueva !== confirmacion) {
      this.mensaje.set('Las dos contraseñas no coinciden.');
      return;
    }
    if (await this.pedir('/api/llave/cambiar', this.json('POST', { nueva }))) {
      (evento.target as HTMLFormElement).reset();
      this.mensaje.set('Contraseña cambiada. La clave de recuperación sigue siendo la misma.');
    }
  }

  protected cambiar(clave: string, evento: Event) {
    this.perfil.update(p => ({ ...p, [clave]: (evento.target as HTMLInputElement).value }));
  }

  async guardar(evento: Event) {
    evento.preventDefault();
    const { actualizado, ...datos } = this.perfil();
    const p = await this.pedir<Perfil>('/api/perfil', this.json('PUT', datos));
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

  private json(method: string, cuerpo: unknown): RequestInit {
    return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) };
  }

  /** Llama al servidor interno; si falla, muestra el mensaje del servidor (o el código) y devuelve null. */
  private async pedir<T>(url: string, opciones?: RequestInit): Promise<T | null> {
    this.ocupado.set(true);
    try {
      const r = await fetch(url, opciones);
      const datos = await r.json().catch(() => null);
      if (!r.ok) {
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
