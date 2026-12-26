import { isSignal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { App } from './app';
import { Cargar } from './cargar';
import { F202 } from './f202';
import { Logs } from './logs';
import { Pendientes } from './pendientes';
import { Planos } from './planos';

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

// --- Fase 1: pantallas del flujo con el servidor simulado (datos inventados) ---

type Ruta = [number, unknown] | (() => Promise<Response>);

/** Servidor simulado: cada ruta "MÉTODO url" o "url" responde lo indicado; lo demás, 404. */
function servidor(rutas: Record<string, Ruta>) {
  return vi.fn(async (url: string, opciones?: RequestInit) => {
    const ruta = rutas[`${opciones?.method ?? 'GET'} ${url}`] ?? rutas[url];
    if (typeof ruta === 'function') return ruta();
    const [status, cuerpo] = ruta ?? [404, { detail: 'no existe' }];
    return new Response(JSON.stringify(cuerpo), { status, headers: { 'Content-Type': 'application/json' } });
  });
}

async function montar<T>(tipo: new (...a: any[]) => T) {
  const fixture = TestBed.createComponent(tipo);
  await fixture.whenStable();
  fixture.detectChanges();
  return { fixture, raiz: fixture.nativeElement as HTMLElement };
}

const PENDIENTE = {
  id: 1, documento: '1000000001', nombre: 'PRUEBA UNO', grupo: 'NUEVA_EPS', dato: 'Peso', formato: '202', campo: 29,
  fuente_revisada: 'historia clínica', pregunta: '¿Cuál fue el peso?', responsable: 'Médico', bloqueante: false,
  pide: ['fecha', 'valor'], respuesta: null, respuestas: null, respondido_por: '', respondido_en: null,
};

describe('Pantallas del flujo', () => {
  beforeEach(() => TestBed.configureTestingModule({}));
  afterEach(() => vi.unstubAllGlobals());

  it('muestra la franja de modo desarrollo y oculta Contraseña', async () => {
    vi.stubGlobal('fetch', servidor({
      '/api/estado': [200, { version: '0.2.0', django: '6.1', compilacion: {}, datos: 'X', datos_modo: 'prueba', modo_desarrollo: true }],
      '/api/llave': [200, { existe: true, desbloqueada: true }],
      '/api/perfil': [200, {}],
      '/api/periodo': [200, { anio: 2026, mes: 10, estado: 'abierto' }],
      '/api/cargas': [200, []],
    }));
    const { raiz } = await montar(App);
    expect(raiz.textContent).toContain('Modo desarrollo: sin ingreso');
    const menu = Array.from(raiz.querySelectorAll('nav > button')).map(b => b.textContent?.trim());
    expect(menu).toContain('4 202');
    expect(menu).not.toContain('Contraseña');
    expect(raiz.textContent).toContain('Octubre 2026');
  });

  it('Procesar está desactivado mientras hay una carga en curso', async () => {
    let terminar!: () => void;
    vi.stubGlobal('fetch', servidor({
      'GET /api/cargas': [200, [{ nombre: 'AC000001.txt', tipo: 'rips', fecha: '2026-11-03 08:00' }]],
      'POST /api/cargas': () => new Promise(r => (terminar = () => r(new Response(JSON.stringify({ archivos: [] }), { status: 201 })))),
    }));
    const { fixture, raiz } = await montar(Cargar);
    const procesar = () => Array.from(raiz.querySelectorAll('button')).find(b => b.textContent?.includes('Procesar'))!;
    expect(procesar().disabled).toBe(false);
    const subida = fixture.componentInstance.subir([new File(['x'], 'US000001.txt')] as unknown as FileList);
    fixture.detectChanges();
    expect(procesar().disabled).toBe(true);
    terminar();
    await subida;
    fixture.detectChanges();
    expect(procesar().disabled).toBe(false);
  });

  it('Pendientes muestra primero los bloqueantes', async () => {
    vi.stubGlobal('fetch', servidor({
      '/api/pendientes': [200, [PENDIENTE, { ...PENDIENTE, id: 2, dato: 'tipo_documento', pide: ['valor'], bloqueante: true,
        pregunta: '¿Cuál es el tipo de documento?' }]],
    }));
    const { raiz } = await montar(Pendientes);
    const filas = raiz.querySelectorAll('tr.bloqueante, tr:not(:first-child)');
    expect(filas[0].textContent).toContain('tipo de documento');
    expect(filas[0].classList).toContain('bloqueante');
    expect(raiz.querySelectorAll('input[name=fecha]').length).toBe(1);  // el peso pide fecha y valor
  });

  it('la tarjeta del 202 bloqueado muestra la pregunta y no el botón Abrir', async () => {
    const base = { filas: 1, pendientes: 1, verificacion: null, resultados: [], desactualizado: false };
    vi.stubGlobal('fetch', servidor({
      '/api/202': [200, [
        { ...base, grupo: 'OTRAS_CONTRIBUTIVO', estado: 'bloqueado', archivo: null,
          preguntas: [{ id: 2, documento: '1000000003', pregunta: '¿Cuál es el tipo de documento de la persona?' }] },
        { ...base, grupo: 'NUEVA_EPS', estado: 'listo', archivo: '202_NUEVA_EPS.xlsx', preguntas: [], verificacion: 'Plantilla sin cambios' },
      ]],
    }));
    const { raiz } = await montar(F202);
    const [bloqueada, lista] = Array.from(raiz.querySelectorAll('article'));
    expect(bloqueada.textContent).toContain('tipo de documento');
    expect(bloqueada.textContent).not.toContain('Abrir en Excel');
    expect(lista.textContent).toContain('Abrir en Excel');
  });

  it('Planos muestra tamaño y huella del zip', async () => {
    vi.stubGlobal('fetch', servidor({
      '/api/202': [200, []],
      '/api/planos': [200, [{ id: 7, plataforma: 'fenix', grupo: 'NUEVA_EPS', nombre: '254830299025_10112026.zip', tamano: 2048,
        huella: 'ab'.repeat(32), lineas: 58, resultados: [] }]],
    }));
    const { raiz } = await montar(Planos);
    expect(raiz.textContent).toContain('2.0 KB');
    expect(raiz.textContent).toContain('ab'.repeat(32));
    expect(raiz.querySelector('a.boton')?.getAttribute('href')).toBe('/api/planos/7/archivo');
  });

  it('Logs marca como regla candidata el error sin regla', async () => {
    vi.stubGlobal('fetch', servidor({
      'POST /api/logs': [200, { plataforma: 'FENIX', radicado: '99999', estado: 'Exitoso', explicaciones: [
        { registro: 6, campo: 84, tipo: 'WA', mensaje: 'TSH', correccion: 'Revisar', regla: 'R202-TSH-2-DIAS' },
        { registro: 2, campo: 7, tipo: 'CE', mensaje: 'Desconocido', correccion: '', regla: null }] }],
    }));
    const { fixture, raiz } = await montar(Logs);
    await fixture.componentInstance.subir(new File(['x'], 'log.xlsx'));
    fixture.detectChanges();
    const filas = raiz.querySelectorAll('tr');
    expect(filas[1].textContent).toContain('R202-TSH-2-DIAS');
    expect(filas[2].textContent).toContain('Regla candidata');
    expect(raiz.textContent).toContain('Aplicar respuestas y regenerar el 202');
  });
});
