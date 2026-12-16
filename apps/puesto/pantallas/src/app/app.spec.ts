import { isSignal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { App } from './app';

const SECRETO = 'SECRETO-DE-PRUEBA-2026';

/** Servidor interno simulado: base creada y bloqueada; cualquier intento de abrir falla con 401. */
function servidorBloqueado() {
  return vi.fn(async (url: string) => {
    const respuestas: Record<string, [number, unknown]> = {
      '/api/estado': [200, { version: '0.2.0', django: '6.1.4', compilacion: { compilacion: 'desarrollo' }, datos: 'X', datos_modo: 'prueba' }],
      '/api/llave': [200, { existe: true, desbloqueada: false }],
      '/api/llave/abrir': [401, { detail: 'Contraseña o clave de recuperación incorrecta.' }],
    };
    const [status, cuerpo] = respuestas[url] ?? [404, { detail: 'no existe' }];
    return new Response(JSON.stringify(cuerpo), { status, headers: { 'Content-Type': 'application/json' } });
  });
}

/** Ningún rastro del secreto: ni en las señales del componente, ni en el HTML, ni en el valor de algún campo. */
function sinRastro(componente: object, raiz: HTMLElement) {
  for (const [nombre, valor] of Object.entries(componente)) {
    if (isSignal(valor)) expect(JSON.stringify(valor()) ?? '', `señal ${nombre}`).not.toContain(SECRETO);
  }
  expect(raiz.innerHTML).not.toContain(SECRETO);
  raiz.querySelectorAll('input').forEach(campo => expect(campo.value).not.toContain(SECRETO));
}

async function abrirPantallaBloqueada() {
  const fixture = TestBed.createComponent(App);
  await fixture.whenStable();
  fixture.detectChanges();
  const raiz = fixture.nativeElement as HTMLElement;
  return { fixture, raiz, campo: () => raiz.querySelector('form input') as HTMLInputElement };
}

describe('Pantalla de contraseña', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', servidorBloqueado());
    TestBed.configureTestingModule({ imports: [App] });
  });
  afterEach(() => vi.unstubAllGlobals());

  it('al cambiar a la clave de recuperación vacía el campo y no deja la contraseña en ninguna parte', async () => {
    const { fixture, raiz, campo } = await abrirPantallaBloqueada();
    expect(campo().type).toBe('password');
    campo().value = SECRETO;
    campo().dispatchEvent(new Event('input'));

    const cambiar = Array.from(raiz.querySelectorAll('button')).find(b => b.textContent?.includes('clave de recuperación'))!;
    cambiar.click();
    fixture.detectChanges();
    await fixture.whenStable();

    expect(campo().type).toBe('text');  // ahora se ve en claro: por eso debe estar vacío
    expect(campo().value).toBe('');
    sinRastro(fixture.componentInstance, raiz);
  });

  it('después de un intento fallido el campo queda vacío y el secreto no queda en el estado', async () => {
    const { fixture, raiz, campo } = await abrirPantallaBloqueada();
    campo().value = SECRETO;
    (raiz.querySelector('form') as HTMLFormElement).dispatchEvent(new Event('submit'));
    await fixture.whenStable();
    fixture.detectChanges();

    expect(raiz.textContent).toContain('incorrecta');
    expect(campo().value).toBe('');
    sinRastro(fixture.componentInstance, raiz);
  });
});
