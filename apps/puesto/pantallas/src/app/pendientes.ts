import { Component, computed, inject, signal } from '@angular/core';

import { Api } from './api';

export interface Pendiente {
  id: number; documento: string; nombre: string; grupo: string; dato: string; formato: string; campo: number;
  fuente_revisada: string; pregunta: string; responsable: string; bloqueante: boolean; pide: string[];
  respuesta: string | null; respuestas: Record<string, string> | null; respondido_por: string; respondido_en: string | null;
}

// Pantalla 3, Pendientes: las preguntas que ninguna fuente responde, con los bloqueantes primero y en rojo (sin ellos
// no se genera el archivo de esa EPS). Se puede ver solo lo de un responsable. Cada pregunta pide uno o dos datos
// (fecha y valor, en peso, talla y laboratorios); la respuesta entra al formato como «suministrado por el usuario» la
// próxima vez que se genere el 202.
@Component({
  selector: 'app-pendientes',
  template: `
    <h2>3. Pendientes</h2>
    <div class="fila-filtros">
      <label>Responsable
        <select (change)="responsable.set($any($event.target).value)">
          <option value="">Todos</option>
          @for (r of responsables(); track r) { <option [value]="r">{{ r }}</option> }
        </select>
      </label>
      <label class="marca"><input type="checkbox" [checked]="verRespondidos()" (change)="verRespondidos.set($any($event.target).checked)" />
        Ver también los ya respondidos</label>
    </div>
    <p class="info">{{ sinResponder() }} sin responder, {{ bloqueantesSinResponder() }} bloquean la entrega.
      Después de responder, genere de nuevo el 202 en «4. 202».</p>
    <table class="tabla">
      <tr><th>Paciente</th><th>Dato</th><th>Pregunta</th><th>Responsable</th><th>Respuesta</th></tr>
      @for (p of visibles(); track p.id) {
        <tr [class.bloqueante]="p.bloqueante && !p.respuesta">
          <td>{{ p.nombre || 'Sin nombre en la base' }}<br /><small>{{ p.documento }}</small></td>
          <td>{{ p.dato }}<br /><small>Formato {{ p.formato }}, campo {{ p.campo }} · revisado: {{ p.fuente_revisada }}</small></td>
          <td>@if (p.bloqueante) { <span class="marca-estado bloqueado">Bloquea</span> } {{ p.pregunta }}</td>
          <td>{{ p.responsable }}</td>
          <td>
            @if (p.respuesta) {
              <strong>{{ textoRespuesta(p) }}</strong><br /><small>{{ p.respondido_por }} · {{ p.respondido_en }}</small>
            } @else {
              <form (submit)="responder($event, p)">
                @for (clave of p.pide; track clave) {
                  <label>{{ clave === 'fecha' ? 'Fecha (AAAA-MM-DD)' : 'Valor' }} <input [name]="clave" /></label>
                }
                <button type="submit" [disabled]="api.ocupado()">Responder</button>
              </form>
            }
          </td>
        </tr>
      } @empty {
        <tr><td colspan="5" class="info">No hay preguntas pendientes. Si todavía no generó el 202, hágalo en «4. 202».</td></tr>
      }
    </table>
  `,
})
export class Pendientes {
  protected readonly api = inject(Api);
  protected readonly lista = signal<Pendiente[]>([]);
  protected readonly responsable = signal('');
  protected readonly verRespondidos = signal(false);
  protected readonly responsables = computed(() => [...new Set(this.lista().map(p => p.responsable))].sort());
  protected readonly sinResponder = computed(() => this.lista().filter(p => !p.respuesta).length);
  protected readonly bloqueantesSinResponder = computed(() => this.lista().filter(p => p.bloqueante && !p.respuesta).length);
  // Los bloqueantes van primero aunque el servidor cambie su orden.
  protected readonly visibles = computed(() => this.lista()
    .filter(p => (!this.responsable() || p.responsable === this.responsable()) && (this.verRespondidos() || !p.respuesta))
    .sort((a, b) => Number(b.bloqueante) - Number(a.bloqueante)));

  constructor() {
    this.cargar();
  }

  private async cargar() {
    const lista = await this.api.pedir<Pendiente[]>('/api/pendientes');
    if (lista) this.lista.set(lista);
  }

  protected textoRespuesta(p: Pendiente) {
    return p.respuestas ? Object.entries(p.respuestas).map(([k, v]) => (p.pide.length > 1 ? `${k}: ` : '') + v).join(' · ') : p.respuesta;
  }

  async responder(evento: Event, p: Pendiente) {
    evento.preventDefault();
    const formulario = new FormData(evento.target as HTMLFormElement);
    const cuerpo = Object.fromEntries(p.pide.map(clave => [clave, String(formulario.get(clave) ?? '').trim()]));
    const hecho = await this.api.pedir<Pendiente>(`/api/pendientes/${p.id}/responder`, this.api.json('POST', cuerpo));
    if (hecho) {
      this.lista.update(lista => lista.map(x => (x.id === hecho.id ? hecho : x)));
      this.api.mensaje.set('Respuesta guardada. Entra al 202 la próxima vez que lo genere.');
    }
  }
}
