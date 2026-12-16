import { Component, signal } from '@angular/core';

// Etapa 0: solo comprueba que pantallas, servidor interno, motor y Excel funcionan juntos.
@Component({
  selector: 'app-root',
  template: `
    <main>
      <h1>Asistente de Informes PS</h1>
      <p>Versión del motor: {{ version() || 'conectando…' }}</p>
      <button (click)="probarExcel()" [disabled]="ocupado()">Probar Excel</button>
      @if (mensaje()) {
        <p role="status">{{ mensaje() }}</p>
      }
    </main>
  `,
  styles: [`
    main { font-family: system-ui, sans-serif; max-width: 640px; margin: 48px auto; padding: 0 16px; }
    button { font-size: 1rem; padding: 8px 16px; }
  `],
})
export class App {
  protected readonly version = signal('');
  protected readonly mensaje = signal('');
  protected readonly ocupado = signal(false);

  constructor() {
    fetch('/api/estado')
      .then(r => r.json())
      .then(d => this.version.set(d.version))
      .catch(() => this.mensaje.set('No se pudo conectar con el servidor interno.'));
  }

  async probarExcel() {
    this.ocupado.set(true);
    this.mensaje.set('Abriendo Excel…');
    try {
      const r = await fetch('/api/prueba-excel', { method: 'POST' });
      const d = await r.json();
      this.mensaje.set(r.ok ? `Excel funcionó. Archivo: ${d.archivo}` : `Error: ${d.detail ?? r.status}`);
    } catch {
      this.mensaje.set('Error: no hubo respuesta del servidor interno.');
    } finally {
      this.ocupado.set(false);
    }
  }
}
