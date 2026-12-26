import { Component, inject, signal } from '@angular/core';

import { Api } from './api';

interface Subido { nombre: string; reconocido: boolean; tipo?: string; ya_cargado?: boolean; detalle?: string }
interface Cargado { nombre: string; tipo: string; fecha: string }
interface Resumen { personas: number; atenciones: number; hallazgos: number; problemas_rips: string[]; historias_excluidas: number }

const TIPOS: Partial<Record<string, string>> = { rips: 'RIPS', historias: 'Historias clínicas', plantilla_202: 'Plantilla del 202' };

// Pantalla 1, Cargar: se arrastran o se escogen los RIPS (sueltos o en zip), las historias en PDF y, si cambió, la
// plantilla del 202. El servidor los guarda cifrados y dice cuál reconoció y cuál ya estaba. «Procesar» arma la base del
// mes y solo se puede usar cuando terminó la carga (error 1 del diseño: procesar con archivos a medio subir).
@Component({
  selector: 'app-cargar',
  template: `
    <h2>1. Cargar archivos del mes</h2>
    <label class="zona-carga" [class.encima]="encima()"
           (dragover)="$event.preventDefault(); encima.set(true)" (dragleave)="encima.set(false)"
           (drop)="$event.preventDefault(); encima.set(false); subir($event.dataTransfer?.files)">
      Arrastre aquí los RIPS, las historias clínicas (PDF o zip) y la plantilla del 202, o
      <input type="file" multiple accept=".txt,.zip,.pdf,.xlsx" (change)="subir($any($event.target).files); $any($event.target).value = ''" />
    </label>
    @if (subiendo()) { <p class="info" role="status">Subiendo archivos… espere a que termine para procesar.</p> }

    @if (ultimos().length) {
      <h3>Resultado de la última carga</h3>
      <table class="tabla">
        <tr><th>Archivo</th><th>Tipo</th><th>Estado</th></tr>
        @for (a of ultimos(); track a.nombre) {
          <tr>
            <td>{{ a.nombre }}</td>
            <td>{{ a.tipo ? tipos[a.tipo] : '—' }}</td>
            <td>
              @if (!a.reconocido) { <span class="marca-estado critico">No reconocido</span> {{ a.detalle }} }
              @else if (a.ya_cargado) { <span class="marca-estado">Ya estaba cargado</span> }
              @else { <span class="marca-estado listo">Cargado</span> }
            </td>
          </tr>
        }
      </table>
    }

    <h3>Archivos del mes ({{ cargados().length }})</h3>
    @if (cargados().length) {
      <table class="tabla">
        <tr><th>Archivo</th><th>Tipo</th><th>Cargado</th></tr>
        @for (c of cargados(); track $index) { <tr><td>{{ c.nombre }}</td><td>{{ tipos[c.tipo] ?? c.tipo }}</td><td>{{ c.fecha }}</td></tr> }
      </table>
    } @else {
      <p class="info">Todavía no hay archivos de este mes.</p>
    }

    <button (click)="procesar()" [disabled]="subiendo() || api.ocupado() || !cargados().length">Procesar</button>
    @if (resumen(); as r) {
      <p role="status">Base del mes lista: {{ r.personas }} personas, {{ r.atenciones }} consultas y {{ r.hallazgos }} hallazgos
        del cruce. {{ r.historias_excluidas ? r.historias_excluidas + ' historias no se usaron (escaneadas, de otro mes o repetidas).' : '' }}</p>
      @for (p of r.problemas_rips; track $index) { <p class="info">RIPS: {{ p }}</p> }
    }
  `,
})
export class Cargar {
  protected readonly api = inject(Api);
  protected readonly tipos = TIPOS;
  protected readonly encima = signal(false);
  protected readonly subiendo = signal(false);
  protected readonly ultimos = signal<Subido[]>([]);
  protected readonly cargados = signal<Cargado[]>([]);
  protected readonly resumen = signal<Resumen | null>(null);

  constructor() {
    this.listar();
  }

  private async listar() {
    const lista = await this.api.pedir<Cargado[]>('/api/cargas');
    if (lista) this.cargados.set(lista);
  }

  async subir(archivos: FileList | null | undefined) {
    if (!archivos?.length) return;
    this.subiendo.set(true);
    try {
      const r = await this.api.pedir<{ archivos: Subido[] }>('/api/cargas', this.api.archivos('archivos', Array.from(archivos)));
      if (r) {
        this.ultimos.set(r.archivos);
        this.resumen.set(null);  // la base anterior ya no incluye lo que se acaba de subir
        this.api.mensaje.set('Archivos cargados. Cuando termine de cargar todo, pulse Procesar.');
      }
      await this.listar();
    } finally {
      this.subiendo.set(false);
    }
  }

  async procesar() {
    const r = await this.api.pedir<Resumen>('/api/procesar', { method: 'POST' });
    if (r) {
      this.resumen.set(r);
      this.api.mensaje.set('Base del mes lista. Siga con «2. Base» o con «3. Pendientes».');
    }
  }
}
