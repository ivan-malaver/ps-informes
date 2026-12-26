import { Component, computed, inject, signal } from '@angular/core';

import { Api, nombreGrupo } from './api';

interface Fila {
  documento: string; tipo_documento: string; nombre1: string; nombre2: string; apellido1: string; apellido2: string;
  entidad: string; regimen: string; grupo_eps: string; curso_vida: string; fecha: string; codigo: string; con_historia: boolean;
}
interface Hallazgo { tipo: string; documento: string; fecha: string; detalle: string }

const HALLAZGOS: Record<string, string> = {
  facturada_sin_historia: 'Facturada sin historia', historia_sin_rips: 'Historia sin RIPS', otro_mes: 'De otro mes',
  fecha_distinta: 'Fecha distinta', urgencias: 'Facturada como urgencias', identidad: 'Diferencia de identidad',
};

// Pantalla 2, Base: las personas atendidas en medicina en el mes (una fila por consulta) y, arriba, los hallazgos del
// cruce entre RIPS e historias, que sirven de filtro. Nunca se muestra texto clínico libre: el servidor no lo envía.
@Component({
  selector: 'app-base',
  template: `
    <h2>2. Base del mes</h2>
    @if (resumenHallazgos().length) {
      <p class="info">Hallazgos del cruce (pulse uno para ver solo esas personas):</p>
      <div class="fila-filtros">
        @for (h of resumenHallazgos(); track h.tipo) {
          <button type="button" [class.secundario]="hallazgo() !== h.tipo" (click)="filtrarHallazgo(h.tipo)">
            {{ nombreHallazgo(h.tipo) }} ({{ h.cantidad }})
          </button>
        }
      </div>
    }
    <div class="fila-filtros">
      <label>EPS (grupo de los formatos)
        <select (change)="filtrarGrupo($any($event.target).value)">
          <option value="">Todas</option>
          @for (g of grupos(); track g) { <option [value]="g" [selected]="g === grupo()">{{ nombreGrupo(g) }}</option> }
        </select>
      </label>
    </div>
    <table class="tabla">
      <tr><th>Documento</th><th>Nombre</th><th>EPS y régimen</th><th>Curso de vida</th><th>Fecha</th><th>Consulta</th><th>Historia</th></tr>
      @for (f of filas(); track $index) {
        <tr>
          <td>{{ f.tipo_documento }} {{ f.documento }}</td>
          <td>{{ f.nombre1 }} {{ f.nombre2 }} {{ f.apellido1 }} {{ f.apellido2 }}</td>
          <td>{{ f.entidad }} · {{ f.regimen }}</td>
          <td>{{ f.curso_vida }}</td>
          <td>{{ f.fecha }}</td>
          <td>{{ f.codigo }}</td>
          <td>{{ f.con_historia ? 'Sí' : 'No' }}</td>
        </tr>
      } @empty {
        <tr><td colspan="7" class="info">Sin personas. Si ya cargó los archivos, pulse Procesar en «1. Cargar».</td></tr>
      }
    </table>
  `,
})
export class Base {
  private readonly api = inject(Api);
  protected readonly nombreGrupo = nombreGrupo;
  protected readonly filas = signal<Fila[]>([]);
  protected readonly hallazgos = signal<Hallazgo[]>([]);
  protected readonly grupo = signal('');
  protected readonly hallazgo = signal('');
  protected readonly grupos = signal<string[]>([]);
  protected readonly resumenHallazgos = computed(() => {
    const conteo = new Map<string, number>();
    for (const h of this.hallazgos()) conteo.set(h.tipo, (conteo.get(h.tipo) ?? 0) + 1);
    return [...conteo].map(([tipo, cantidad]) => ({ tipo, cantidad }));
  });

  constructor() {
    this.cargar();
  }

  private async cargar() {
    const [filas, hallazgos] = await Promise.all([this.api.pedir<Fila[]>('/api/base'), this.api.pedir<Hallazgo[]>('/api/hallazgos')]);
    if (filas) {
      this.filas.set(filas);
      this.grupos.set([...new Set(filas.map(f => f.grupo_eps))].sort());
    }
    if (hallazgos) this.hallazgos.set(hallazgos);
  }

  protected nombreHallazgo(tipo: string) {
    return HALLAZGOS[tipo] ?? tipo.replaceAll('_', ' ');
  }

  protected filtrarGrupo(grupo: string) {
    this.grupo.set(grupo);
    this.filtrar();
  }

  protected filtrarHallazgo(tipo: string) {
    this.hallazgo.set(this.hallazgo() === tipo ? '' : tipo);  // pulsar otra vez el mismo hallazgo quita el filtro
    this.filtrar();
  }

  private async filtrar() {
    const parametros = new URLSearchParams();
    if (this.grupo()) parametros.set('grupo', this.grupo());
    if (this.hallazgo()) parametros.set('hallazgo', this.hallazgo());
    const filas = await this.api.pedir<Fila[]>(`/api/base?${parametros}`);
    if (filas) this.filas.set(filas);
  }
}
