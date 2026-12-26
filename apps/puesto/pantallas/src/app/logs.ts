import { Component, inject, signal } from '@angular/core';

import { Api } from './api';

interface Explicacion { registro: number; campo: number | null; tipo: string; mensaje: string; correccion: string; regla: string | null }
export interface LogLeido { plataforma: string; radicado: string; estado: string; explicaciones: Explicacion[] }

// Pantalla 6, Logs: se sube el Excel de errores que devolvió Fénix o SIGIRES. Cada error sale en español con su
// registro, campo y la corrección propuesta. Si ninguna regla del programa lo explica, queda como «regla candidata»
// para que el administrador decida si la agrega.
@Component({
  selector: 'app-logs',
  template: `
    <h2>6. Logs de las plataformas</h2>
    <label>Archivo de errores descargado de Fénix o SIGIRES (sin abrirlo ni guardarlo con otro programa)
      <input type="file" accept=".xlsx,.xls" (change)="subir($any($event.target).files?.[0]); $any($event.target).value = ''" />
    </label>
    @if (log(); as l) {
      <p><strong>{{ l.plataforma }}</strong> · radicado {{ l.radicado }} · {{ l.estado }} · {{ l.explicaciones.length }} observaciones</p>
      <table class="tabla">
        <tr><th>Registro</th><th>Campo</th><th>Tipo</th><th>Qué pasa</th><th>Cómo corregir</th><th>Regla</th></tr>
        @for (e of l.explicaciones; track $index) {
          <tr>
            <td>{{ e.registro }}</td>
            <td>{{ e.campo ?? '—' }}</td>
            <td>{{ e.tipo }}</td>
            <td>{{ e.mensaje }}</td>
            <td>{{ e.correccion }}</td>
            <td>@if (e.regla) { {{ e.regla }} } @else { <span class="marca-estado candidata">Regla candidata</span> }</td>
          </tr>
        }
      </table>
      <!-- V-17: el botón no cambia datos por su cuenta; las correcciones se responden en Pendientes y aquí se regenera -->
      <p class="info">Corrija lo que indica cada error respondiendo en «3. Pendientes»; luego regenere el 202 con esas respuestas.</p>
      <button (click)="regenerar()" [disabled]="api.ocupado()">Aplicar respuestas y regenerar el 202</button>
    }
  `,
})
export class Logs {
  protected readonly api = inject(Api);
  protected readonly log = signal<LogLeido | null>(null);

  async subir(archivo: File | undefined) {
    if (!archivo) return;
    const leido = await this.api.pedir<LogLeido>('/api/logs', this.api.archivos('archivo', [archivo]));
    if (leido) {
      this.log.set(leido);
      const sinRegla = leido.explicaciones.filter(e => !e.regla).length;
      this.api.mensaje.set(sinRegla ? `${sinRegla} errores sin regla quedaron como candidatas para el administrador.` : 'Todos los errores tienen explicación.');
    }
  }

  /** Vuelve a generar el 202 con la última fecha de corte y las respuestas dadas en Pendientes. */
  async regenerar() {
    const r = await this.api.pedir<{ filas: number; pendientes: number }>('/api/202/generar', this.api.json('POST', {}));
    if (r) this.api.mensaje.set(`202 regenerado: ${r.filas} personas, ${r.pendientes} preguntas sin responder. Revise «4. 202».`);
  }
}
