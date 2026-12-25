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

type Seccion = 'puesto' | 'excel' | 'contrasena';

const SECCIONES: { clave: Seccion; etiqueta: string }[] = [
  { clave: 'puesto', etiqueta: 'Mi puesto' },
  { clave: 'excel', etiqueta: 'Excel' },
  { clave: 'contrasena', etiqueta: 'Contraseña' },
];

// Etapa 0.1: base cifrada (contraseña y clave de recuperación), perfil del puesto y prueba de Excel.
@Component({
  selector: 'app-root',
  template: `
    <header>
      <div class="marca-app">
        <span class="sello" aria-hidden="true">+</span>
        <div>
          <strong>Asistente de Informes PS</strong>
          <small>{{ perfil()['nombre_puesto'] || 'Puesto de salud' }}{{ perfil()['institucion'] ? ' · ' + perfil()['institucion'] : '' }}</small>
        </div>
      </div>
      @if (estado(); as e) {
        <small class="version" [title]="'Datos en: ' + e.datos + ' (' + e.datos_modo + ')'">
          Versión {{ e.version }} · {{ e.compilacion.commit ?? e.compilacion.compilacion }}
        </small>
      }
    </header>

    @if (recuperacion()) {
      <section class="centro">
        <div class="tarjeta aviso">
          <h2>Clave de recuperación</h2>
          <p>Si olvida la contraseña, esta clave es la <strong>única</strong> forma de abrir los datos. Se muestra solo esta vez.
             Anótela y entréguela al administrador del programa.</p>
          <p class="clave">{{ recuperacion() }}</p>
          <label class="marca">
            <input type="checkbox" [checked]="claveAnotada()" (change)="claveAnotada.set($any($event.target).checked)" />
            Ya anoté la clave de recuperación
          </label>
          <button (click)="recuperacion.set(''); claveAnotada.set(false)" [disabled]="!claveAnotada()">Continuar</button>
        </div>
      </section>
    } @else if (llave(); as l) {
      @if (!l.existe) {
        <section class="centro">
          <form class="tarjeta" (submit)="crearContrasena($event, nueva.value, confirmacion.value)">
            <h2>Crear contraseña</h2>
            <p class="info">Los datos del puesto se guardan cifrados. Cree una contraseña de al menos 10 caracteres.</p>
            <label>Contraseña <input #nueva type="password" autocomplete="new-password" /></label>
            <label>Repita la contraseña <input #confirmacion type="password" autocomplete="new-password" /></label>
            <button type="submit" [disabled]="ocupado()">Crear</button>
          </form>
        </section>
      } @else if (!l.desbloqueada) {
        <section class="centro">
          <form class="tarjeta" (submit)="abrir($event, secreto.value)">
            <h2>Escriba la contraseña</h2>
            <label>{{ usarRecuperacion() ? 'Clave de recuperación' : 'Contraseña' }}
              <input #secreto [type]="usarRecuperacion() ? 'text' : 'password'" autocomplete="current-password" />
            </label>
            <button type="submit" [disabled]="ocupado()">Abrir</button>
            <!-- se vacía el campo: si no, la contraseña escrita quedaría visible al pasar a texto normal -->
            <button type="button" class="enlace" (click)="secreto.value = ''; usarRecuperacion.set(!usarRecuperacion())">
              {{ usarRecuperacion() ? 'Usar la contraseña' : 'Olvidé la contraseña: usar la clave de recuperación' }}
            </button>
          </form>
        </section>
      } @else {
        <div class="cuerpo">
          <nav aria-label="Secciones">
            @for (s of secciones; track s.clave) {
              <button type="button" [class.activa]="vista() === s.clave" [attr.aria-current]="vista() === s.clave ? 'page' : null"
                      (click)="vista.set(s.clave); mensaje.set('')">{{ s.etiqueta }}</button>
            }
            <p class="proximas">Próximamente (etapa 1)</p>
            @for (p of proximas; track p) { <span class="deshabilitada">{{ p }}</span> }
          </nav>

          <section class="contenido">
            @switch (vista()) {
              @case ('puesto') {
                <h2>Mi puesto</h2>
                <form (submit)="guardar($event)">
                  <div class="rejilla">
                    @for (c of campos; track c.clave) {
                      <label>{{ c.etiqueta }}
                        <input [name]="c.clave" [value]="perfil()[c.clave] ?? ''" (input)="cambiar(c.clave, $event)" />
                      </label>
                    }
                  </div>
                  <button type="submit" [disabled]="ocupado()">Guardar</button>
                  @if (perfil()['actualizado']) { <span class="info">Guardado: {{ perfil()['actualizado'] }}</span> }
                </form>
              }
              @case ('excel') {
                <h2>Excel</h2>
                <p class="info">Abre el Excel del equipo, escribe un archivo de prueba en la carpeta de datos y lo cierra.</p>
                <button (click)="probarExcel()" [disabled]="ocupado()">Probar Excel</button>
              }
              @case ('contrasena') {
                <h2>Cambiar contraseña</h2>
                <form class="angosto" (submit)="cambiarContrasena($event, otra.value, otraConfirmacion.value)">
                  <p class="info">Mínimo 10 caracteres. La clave de recuperación sigue siendo la misma.</p>
                  <label>Nueva contraseña <input #otra type="password" autocomplete="new-password" /></label>
                  <label>Repita la nueva contraseña <input #otraConfirmacion type="password" autocomplete="new-password" /></label>
                  <button type="submit" [disabled]="ocupado()">Cambiar</button>
                </form>
              }
            }
          </section>
        </div>
      }
    } @else {
      <section class="centro"><p class="info">Conectando…</p></section>
    }

    <footer>
      @if (mensaje()) { <p role="status">{{ mensaje() }}</p> }
    </footer>
  `,
  styles: [`
    :host {
      --azul: #1f5f8b; --verde: #2f8f73; --verde-suave: #e6f3ef; --fondo: #f3f7f8; --borde: #d5e2e5;
      --texto: #22343c; --tenue: #5f727a;
      display: grid; grid-template-rows: auto 1fr auto; height: 100vh;
      font-family: "Segoe UI", system-ui, sans-serif; color: var(--texto); background: var(--fondo);
    }
    header {
      display: flex; justify-content: space-between; align-items: center; padding: 10px 24px;
      background: linear-gradient(90deg, var(--azul), var(--verde)); color: #fff;
    }
    .marca-app { display: flex; gap: 12px; align-items: center; }
    .marca-app small { display: block; opacity: .85; font-size: .8rem; }
    .sello {
      width: 34px; height: 34px; border-radius: 50%; background: #fff; color: var(--verde);
      display: grid; place-items: center; font-weight: 700; font-size: 1.3rem;
    }
    .version { opacity: .8; font-size: .75rem; }
    .centro { display: grid; place-items: center; overflow: auto; padding: 16px; }
    .tarjeta {
      background: #fff; border: 1px solid var(--borde); border-radius: 10px; padding: 20px 28px; width: min(440px, 100%);
      box-sizing: border-box; box-shadow: 0 2px 10px rgb(31 95 139 / 8%);
    }
    .cuerpo { display: grid; grid-template-columns: 200px 1fr; min-height: 0; }
    nav { background: #fff; border-right: 1px solid var(--borde); padding: 16px 0; display: flex; flex-direction: column; }
    nav button {
      background: none; border-left: 3px solid transparent; border-radius: 0; margin: 0;
      color: var(--texto); text-align: left; padding: 10px 20px;
    }
    nav button:hover:not(:disabled) { background: var(--fondo); }
    nav button.activa { border-left-color: var(--verde); background: var(--verde-suave); color: var(--azul); font-weight: 600; }
    .proximas { margin: 20px 20px 4px; font-size: .7rem; text-transform: uppercase; letter-spacing: .06em; color: var(--tenue); }
    .deshabilitada { padding: 6px 20px; font-size: .85rem; color: #8a9da4; }
    .contenido { padding: 20px 32px; overflow: auto; }
    .rejilla { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 20px; }
    .angosto { max-width: 420px; }
    h2 { margin: 0 0 12px; font-size: 1.2rem; font-weight: 600; color: var(--azul); }
    label { display: block; margin: 6px 0; font-size: .85rem; color: var(--tenue); }
    input:not([type=checkbox]) {
      display: block; width: 100%; margin-top: 3px; padding: 7px 9px; font: inherit; font-size: .95rem; color: var(--texto);
      border: 1px solid var(--borde); border-radius: 6px; box-sizing: border-box; background: #fff;
    }
    input:focus { outline: 2px solid var(--verde); outline-offset: 0; border-color: var(--verde); }
    button {
      font: inherit; padding: 8px 20px; margin: 12px 8px 0 0; border: none; border-radius: 6px;
      background: var(--azul); color: #fff; cursor: pointer;
    }
    button:hover:not(:disabled) { background: var(--verde); }
    button:disabled { opacity: .5; cursor: default; }
    button:focus-visible { outline: 2px solid var(--verde); outline-offset: 2px; }
    .enlace { display: block; background: none; color: var(--azul); text-decoration: underline; padding: 8px 0; }
    .enlace:hover:not(:disabled) { background: none; color: var(--verde); }
    .info { color: var(--tenue); font-size: .85rem; margin-left: 4px; }
    .aviso { border-top: 4px solid #c58b1c; }
    .clave {
      font-family: Consolas, monospace; font-size: 1.3rem; letter-spacing: 1px; user-select: all;
      background: var(--verde-suave); padding: 8px 12px; border-radius: 6px;
    }
    .marca { display: flex; gap: 8px; align-items: center; color: var(--texto); }
    footer { min-height: 36px; padding: 0 24px; background: #fff; border-top: 1px solid var(--borde); display: flex; align-items: center; }
    footer p { margin: 0; font-size: .85rem; color: var(--azul); }
    @media (max-width: 640px) { .cuerpo { grid-template-columns: 1fr; } nav { flex-direction: row; flex-wrap: wrap; } .rejilla { grid-template-columns: 1fr; } }
  `],
})
export class App {
  protected readonly campos = CAMPOS;
  protected readonly secciones = SECCIONES;
  protected readonly proximas = ['Formatos del mes', 'RIPS e historias', 'Archivo 202', 'Entrega'];
  protected readonly vista = signal<Seccion>('puesto');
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
