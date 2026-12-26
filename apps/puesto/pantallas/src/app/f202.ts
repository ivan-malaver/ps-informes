import { Component, inject, signal } from '@angular/core';

import { Api, nombreGrupo } from './api';

export interface Tarjeta202 {
  grupo: string; estado: 'listo' | 'con_errores' | 'bloqueado' | 'vacio'; filas: number; pendientes: number;
  preguntas: { id: number; documento: string; pregunta: string }[]; verificacion: string | null; archivo: string | null;
  resultados: { codigo: string; severidad: string; mensaje: string; cantidad: number }[]; desactualizado: boolean;
}

const ESTADOS: Record<string, string> = { listo: 'Listo', con_errores: 'Con errores', bloqueado: 'Bloqueado', vacio: 'Sin personas' };

// Pantalla 4, 202: se escribe la fecha de corte (la del nombre del zip de Fénix) y «Generar» llena la plantilla oficial.
// Sale una tarjeta por archivo (consolidado y cada grupo de EPS) con su semáforo, filas y pendientes. Un archivo
// bloqueado no se generó: en vez de «Abrir en Excel» muestra las preguntas que hay que responder (P-11).
@Component({
  selector: 'app-f202',
  template: `
    <h2>4. Archivo 202</h2>
    <form class="fila-filtros" (submit)="generar($event, corte.value)">
      <label>Fecha de corte (fecha del archivo para Fénix)
        <input #corte type="date" [value]="fechaCorte()" />
      </label>
      <button type="submit" [disabled]="api.ocupado()">Generar</button>
      @if (tarjetas().length) {
        <button type="button" class="secundario" (click)="abrir('REVISION')" [disabled]="api.ocupado()">Abrir archivo de revisión</button>
      }
    </form>
    @if (api.ocupado()) { <p class="info" role="status">Llenando la plantilla en Excel. Puede tardar unos minutos; no cierre el programa.</p> }

    <div class="tarjetas">
      @for (t of tarjetas(); track t.grupo) {
        <article class="tarjeta-estado" [class]="'tarjeta-estado ' + t.estado">
          <h3>{{ nombreGrupo(t.grupo) }} <span class="marca-estado" [class]="'marca-estado ' + t.estado">{{ estados[t.estado] }}</span></h3>
          <p>{{ t.filas }} personas · {{ t.pendientes }} pendientes</p>
          @if (t.desactualizado) { <p class="info">Hay respuestas nuevas: genere de nuevo para que entren.</p> }
          @if (t.estado === 'bloqueado') {
            <p><strong>No se generó.</strong> Responda en «3. Pendientes»:</p>
            <ul>
              @for (p of t.preguntas; track p.id) { <li>{{ p.documento }}: {{ p.pregunta }}</li> }
              @for (r of criticos(t); track r.codigo) { <li>{{ r.mensaje }} ({{ r.cantidad }})</li> }
            </ul>
          } @else if (t.archivo) {
            <p class="info">{{ t.verificacion }}</p>
            @for (r of t.resultados; track r.codigo) {
              @if (r.severidad === 'error') { <p class="info">{{ r.mensaje }}: {{ r.cantidad }}</p> }
            }
            <button (click)="abrir(t.grupo)" [disabled]="api.ocupado()">Abrir en Excel</button>
          }
        </article>
      } @empty {
        <p class="info">Todavía no se ha generado el 202 de este mes.</p>
      }
    </div>
  `,
})
export class F202 {
  protected readonly api = inject(Api);
  protected readonly nombreGrupo = nombreGrupo;
  protected readonly estados = ESTADOS;
  protected readonly tarjetas = signal<Tarjeta202[]>([]);
  protected readonly fechaCorte = signal(new Date().toISOString().slice(0, 10));

  constructor() {
    this.cargar();
  }

  private async cargar() {
    const [tarjetas, periodo] = await Promise.all([
      this.api.pedir<Tarjeta202[]>('/api/202'), this.api.pedir<{ fecha_corte: string }>('/api/periodo')]);
    if (tarjetas) this.tarjetas.set(tarjetas);
    if (periodo?.fecha_corte) this.fechaCorte.set(periodo.fecha_corte);  // la última usada en este mes
  }

  protected criticos(t: Tarjeta202) {
    return t.resultados.filter(r => r.severidad === 'critico');
  }

  async generar(evento: Event, corte: string) {
    evento.preventDefault();
    const r = await this.api.pedir<{ filas: number; pendientes: number }>('/api/202/generar', this.api.json('POST', { fecha_corte: corte }));
    if (r) {
      this.fechaCorte.set(corte);
      await this.cargar();
      const listos = this.tarjetas().filter(t => t.archivo).length;
      const bloqueados = this.tarjetas().filter(t => t.estado === 'bloqueado').length;
      this.api.mensaje.set(`202 de ${r.filas} personas: ${listos} archivos listos, ${bloqueados} bloqueados, `
        + `${r.pendientes} preguntas sin responder.`);
    }
  }

  async abrir(grupo: string) {
    const r = await this.api.pedir<{ abierto: string }>(`/api/202/${grupo}/abrir`, { method: 'POST' });
    if (r) this.api.mensaje.set(`Abierto en Excel: ${r.abierto}`);
  }
}
