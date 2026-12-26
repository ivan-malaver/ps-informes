import { Component, computed, inject, signal } from '@angular/core';

import { Api, MESES } from './api';
import { Base } from './base';
import { Cargar } from './cargar';
import { F202 } from './f202';
import { Logs } from './logs';
import { Pendientes } from './pendientes';
import { Planos } from './planos';

interface Estado {
  version: string;
  django: string;
  compilacion: { compilacion?: string; fecha?: string; commit?: string; angular?: string };
  datos: string;
  datos_modo: string;
  modo_desarrollo?: boolean;
}

interface Periodo {
  anio: number;
  mes: number;
  estado: string;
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

type Seccion = 'cargar' | 'base' | 'pendientes' | 'f202' | 'planos' | 'logs' | 'puesto' | 'excel' | 'contrasena';

// Menú lateral: primero el flujo del mes en orden (1 a 6) y después la administración del puesto.
const FLUJO: { clave: Seccion; etiqueta: string }[] = [
  { clave: 'cargar', etiqueta: '1 Cargar' },
  { clave: 'base', etiqueta: '2 Base' },
  { clave: 'pendientes', etiqueta: '3 Pendientes' },
  { clave: 'f202', etiqueta: '4 202' },
  { clave: 'planos', etiqueta: '5 Planos' },
  { clave: 'logs', etiqueta: '6 Logs' },
];

const SECCIONES: { clave: Seccion; etiqueta: string }[] = [
  { clave: 'puesto', etiqueta: 'Mi puesto' },
  { clave: 'excel', etiqueta: 'Excel' },
  { clave: 'contrasena', etiqueta: 'Contraseña' },
];

// Etapa 0.1 y fase 1: base cifrada (contraseña y clave de recuperación), mes de trabajo, flujo del mes (Cargar, Base,
// Pendientes, 202, Planos, Logs), perfil del puesto y prueba de Excel. En modo desarrollo no se pide contraseña: se
// avisa con una franja y se oculta «Contraseña».
@Component({
  selector: 'app-root',
  imports: [Cargar, Base, Pendientes, F202, Planos, Logs],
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
    <div>@if (estado()?.modo_desarrollo) { <p class="franja" role="note">Modo desarrollo: sin ingreso</p> }</div>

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
            <form class="periodo" (submit)="escogerPeriodo($event, mesElegido.value, anioElegido.value)">
              <small>Mes de trabajo</small>
              <strong>{{ periodo() ? meses[periodo()!.mes - 1] + ' ' + periodo()!.anio : 'Sin escoger' }}</strong>
              <select #mesElegido aria-label="Mes">
                @for (m of meses; track $index) { <option [value]="$index + 1" [selected]="$index + 1 === mesSugerido()">{{ m }}</option> }
              </select>
              <input #anioElegido type="number" aria-label="Año" [value]="periodo()?.anio ?? anioActual" />
              <button type="submit" class="secundario" [disabled]="ocupado()">Cambiar mes</button>
            </form>
            @for (s of flujo; track s.clave) {
              <button type="button" [class.activa]="vista() === s.clave" [attr.aria-current]="vista() === s.clave ? 'page' : null"
                      [disabled]="!periodo()" (click)="vista.set(s.clave); mensaje.set('')">{{ s.etiqueta }}</button>
            }
            <p class="proximas">Puesto</p>
            @for (s of seccionesVisibles(); track s.clave) {
              <button type="button" [class.activa]="vista() === s.clave" [attr.aria-current]="vista() === s.clave ? 'page' : null"
                      (click)="vista.set(s.clave); mensaje.set('')">{{ s.etiqueta }}</button>
            }
          </nav>

          <section class="contenido">
            <!-- al cambiar de mes las pantallas se crean de nuevo y piden los datos del mes nuevo -->
            @for (clave of [claveMes()]; track clave) {
            @switch (vista()) {
              @case ('cargar') { <app-cargar /> }
              @case ('base') { <app-base /> }
              @case ('pendientes') { <app-pendientes /> }
              @case ('f202') { <app-f202 /> }
              @case ('planos') { <app-planos /> }
              @case ('logs') { <app-logs /> }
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
      display: grid; grid-template-rows: auto auto 1fr auto; height: 100vh;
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
    .franja { margin: 0; padding: 4px 24px; background: var(--ambar-suave); color: #8a5d00; font-size: .85rem; font-weight: 600; }
    .periodo { padding: 0 16px 12px; margin-bottom: 8px; border-bottom: 1px solid var(--borde); }
    .periodo small { display: block; color: var(--tenue); font-size: .75rem; }
    .periodo button { margin-top: 6px; padding: 6px 12px; }
    .cuerpo { display: grid; grid-template-columns: 220px 1fr; min-height: 0; }
    /* overflow: en ventanas bajas el menú se desplaza; si no, el pie de página tapaba los últimos botones */
    nav { background: #fff; border-right: 1px solid var(--borde); padding: 16px 0; display: flex; flex-direction: column; overflow-y: auto; }
    nav > button {
      background: none; border-left: 3px solid transparent; border-radius: 0; margin: 0;
      color: var(--texto); text-align: left; padding: 10px 20px;
    }
    nav > button:hover:not(:disabled) { background: var(--fondo); }
    nav > button.activa { border-left-color: var(--verde); background: var(--verde-suave); color: var(--azul); font-weight: 600; }
    .proximas { margin: 20px 20px 4px; font-size: .7rem; text-transform: uppercase; letter-spacing: .06em; color: var(--tenue); }
    .contenido { padding: 20px 32px; overflow: auto; }
    .rejilla { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 20px; }
    .angosto { max-width: 420px; }
    .aviso { border-top: 4px solid #c58b1c; }
    .clave {
      font-family: Consolas, monospace; font-size: 1.3rem; letter-spacing: 1px; user-select: all;
      background: var(--verde-suave); padding: 8px 12px; border-radius: 6px;
    }
    .marca { display: flex; gap: 8px; align-items: center; color: var(--texto); }
    footer { min-height: 36px; padding: 0 24px; background: #fff; border-top: 1px solid var(--borde); display: flex; align-items: center; }
    footer p { margin: 0; font-size: .85rem; color: var(--azul); max-height: 4.5em; overflow: auto; }
    @media (max-width: 640px) { .cuerpo { grid-template-columns: 1fr; } nav { flex-direction: row; flex-wrap: wrap; } .rejilla { grid-template-columns: 1fr; } }
  `],
})
export class App {
  private readonly api = inject(Api);
  protected readonly campos = CAMPOS;
  protected readonly flujo = FLUJO;
  protected readonly meses = MESES;
  protected readonly anioActual = new Date().getFullYear();
  protected readonly vista = signal<Seccion>('cargar');
  protected readonly periodo = signal<Periodo | null>(null);
  protected readonly claveMes = computed(() => (this.periodo() ? `${this.periodo()!.anio}-${this.periodo()!.mes}` : ''));
  // Sin mes escogido se sugiere el anterior: los informes se hacen del mes que terminó.
  protected readonly mesSugerido = computed(() => this.periodo()?.mes ?? (new Date().getMonth() || 12));
  protected readonly seccionesVisibles = computed(() =>
    SECCIONES.filter(s => !(s.clave === 'contrasena' && this.estado()?.modo_desarrollo)));
  protected readonly estado = signal<Estado | null>(null);
  protected readonly llave = signal<Llave | null>(null);
  protected readonly perfil = signal<Perfil>({});
  protected readonly recuperacion = signal('');
  protected readonly claveAnotada = signal(false);
  protected readonly usarRecuperacion = signal(false);
  protected readonly mensaje = this.api.mensaje;
  protected readonly ocupado = this.api.ocupado;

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
      const periodo = await this.pedir<Periodo | null>('/api/periodo');
      this.periodo.set(periodo);
    }
  }

  async escogerPeriodo(evento: Event, mes: string, anio: string) {
    evento.preventDefault();
    const p = await this.pedir<Periodo>('/api/periodos', this.json('POST', { anio: Number(anio), mes: Number(mes) }));
    if (p) {
      this.periodo.set(p);
      this.vista.set('cargar');
      this.mensaje.set(`Mes de trabajo: ${MESES[p.mes - 1]} ${p.anio}.`);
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
    return this.api.json(method, cuerpo);
  }

  /** Llama al servidor interno (servicio Api); si falla, el mensaje queda en el pie de página y devuelve null. */
  private pedir<T>(url: string, opciones?: RequestInit): Promise<T | null> {
    return this.api.pedir<T>(url, opciones);
  }
}
