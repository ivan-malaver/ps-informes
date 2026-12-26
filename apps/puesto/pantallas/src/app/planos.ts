import { Component, computed, inject, signal } from '@angular/core';

import { Api, nombreGrupo } from './api';
import { Tarjeta202 } from './f202';

interface Resultado { linea: number; codigo: string; severidad: string; mensaje: string; campos: number[]; correccion: string }
export interface Plano { id: number; plataforma: string; grupo: string; nombre: string; tamano: number; huella: string; lineas: number; resultados: Resultado[] }

// Pantalla 5, Planos: el TXT del 202 para Fénix de cada grupo ya generado. El servidor lo arma desde el 202 en Excel,
// lo revisa con las reglas y, si no hay errores críticos, guarda el zip con el nombre oficial. Aquí se ve el nombre,
// el tamaño y la huella (para comprobar que el archivo subido a Fénix es este) y se guarda el zip. SIGIRES espera su
// anexo técnico (D-07).
@Component({
  selector: 'app-planos',
  template: `
    <h2>5. Archivos planos</h2>
    <h3>Fénix (202)</h3>
    @if (!grupos().length) { <p class="info">Primero genere el 202 en «4. 202». Solo los grupos generados pueden pasar a TXT.</p> }
    @for (g of grupos(); track g) {
      <button (click)="generar(g)" [disabled]="api.ocupado()">TXT de {{ nombreGrupo(g) }}</button>
    }

    @if (rechazo().length) {
      <h3>El TXT no se generó: errores críticos</h3>
      <table class="tabla">
        <tr><th>Línea</th><th>Campos</th><th>Qué pasa</th><th>Cómo corregir</th></tr>
        @for (r of rechazo(); track $index) {
          @if (r.severidad === 'critico') { <tr><td>{{ r.linea }}</td><td>{{ r.campos.join(', ') }}</td><td>{{ r.mensaje }}</td><td>{{ r.correccion }}</td></tr> }
        }
      </table>
    }

    @if (planos().length) {
      <table class="tabla">
        <tr><th>Grupo</th><th>Archivo</th><th>Líneas</th><th>Tamaño</th><th>Huella</th><th>Reglas</th><th></th></tr>
        @for (p of planos(); track p.id) {
          <tr>
            <td>{{ nombreGrupo(p.grupo) }}</td>
            <td>{{ p.nombre }}</td>
            <td>{{ p.lineas }}</td>
            <td>{{ tamano(p.tamano) }}</td>
            <td class="huella">{{ p.huella }}</td>
            <td>{{ resumen(p) }}</td>
            <td><a class="boton" [href]="'/api/planos/' + p.id + '/archivo'" [attr.download]="p.nombre">Guardar zip</a></td>
          </tr>
        }
      </table>
    }

    <h3>SIGIRES (gestantes)</h3>
    <p class="info">Todavía no disponible: falta el anexo técnico de la plataforma.</p>
  `,
})
export class Planos {
  protected readonly api = inject(Api);
  protected readonly nombreGrupo = nombreGrupo;
  private readonly tarjetas = signal<Tarjeta202[]>([]);
  protected readonly planos = signal<Plano[]>([]);
  protected readonly rechazo = signal<Resultado[]>([]);
  protected readonly grupos = computed(() => this.tarjetas().filter(t => t.archivo && t.grupo !== 'CONSOLIDADO').map(t => t.grupo));

  constructor() {
    this.cargar();
  }

  private async cargar() {
    const [tarjetas, planos] = await Promise.all([this.api.pedir<Tarjeta202[]>('/api/202'), this.api.pedir<Plano[]>('/api/planos')]);
    if (tarjetas) this.tarjetas.set(tarjetas);
    if (planos) this.planos.set(planos);
  }

  protected tamano(bytes: number) {
    return bytes < 1024 ? `${bytes} B` : `${(bytes / 1024).toFixed(1)} KB`;
  }

  /** Cuántas advertencias o errores dejaron las reglas (los críticos impiden generar). */
  protected resumen(p: Plano) {
    const errores = p.resultados.filter(r => r.severidad === 'error').length;
    const otros = p.resultados.length - errores;
    return !p.resultados.length ? 'Sin observaciones' : `${errores} errores, ${otros} advertencias`;
  }

  async generar(grupo: string) {
    this.rechazo.set([]);
    const hecho = await this.api.pedir<Plano>(`/api/planos/fenix/${grupo}`, { method: 'POST' });
    if (hecho) {
      this.planos.update(lista => [...lista.filter(p => p.grupo !== grupo), hecho]);
      this.api.mensaje.set(`TXT de Fénix listo: ${hecho.nombre}. Pulse «Guardar zip» para subirlo a la plataforma.`);
    } else if (this.api.error?.resultados) {
      this.rechazo.set(this.api.error.resultados);
    }
  }
}
