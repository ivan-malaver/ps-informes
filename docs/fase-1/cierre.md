# Cierre de la fase 1 — 202 y archivos planos

**Fecha:** 26-12-2026 · **Rama:** `fase-1` · **Plan:** `docs/superpowers/plans/2026-12-18-fase-1-202-y-planos.md`

## Objetivo

Que la app lea los RIPS y las historias de un mes, arme el 202 VINCULADO por EPS, genere el TXT de Fénix validado,
muestre los pendientes y explique los logs de las plataformas, todo probado con octubre de 2026 desde las pantallas.

## Qué quedó hecho

| Tarea | Estado | Commit |
| --- | --- | --- |
| 1 a 3. Lectores de RIPS e historias y base del mes | Hecha | ver `decisiones-pendientes.md` |
| 4. Motor de reglas y reglas del 202 | Hecha | 64e1b35 y anteriores |
| 5 a 7. Receta del 202, plantilla oficial por EPS, TXT de Fénix | Hecha | ver `decisiones-pendientes.md` |
| 8. TXT de SIGIRES | **Sin hacer**: falta el anexo técnico (D-07). La API responde «no disponible» (V-13) | — |
| 9. Logs de Fénix y SIGIRES | Hecha | — |
| 10. Servidor: periodo, carga cifrada, procesar, base y hallazgos | Hecha | ecb019e |
| 11. Servidor: pendientes, 202 por EPS, planos y logs | Hecha | 49edc32, 16ed5a3 |
| 12. Pantallas del flujo | Hecha | 5f96594, 4e74219 |
| 13. Punta a punta con octubre y ejecutable | Hecha, con lo pendiente abajo | ffa8362, 57fdb49 y el commit de este documento |

## Archivos principales

- `nucleo/`: `rips.py`, `historias.py`, `base_mes.py`, `reglas/`, `formatos/f202.py`, `planos.py`, `logs.py`, `excel.py`.
- `apps/puesto/servidor/api/`: `models.py` (Periodo, Carga, Atencion, Hallazgo, Pendiente, Generado, Ajuste,
  ReglaCandidata), `views.py`, `archivos.py` (originales cifrados).
- `apps/puesto/pantallas/src/app/`: `app.ts` (menú y mes de trabajo), `api.ts`, `cargar.ts`, `base.ts`,
  `pendientes.ts`, `f202.ts`, `planos.ts`, `logs.ts`.
- `empaquetado/`: `empaquetar.ps1`, `probar_ejecutable.ps1` (ahora comprueba que no haya modo desarrollo),
  `probar_flujo.ps1` (nuevo).

## Pruebas y resultados

| Prueba | Resultado |
| --- | --- |
| `pytest` sin las suites de Excel (con `PS_PUESTO`) | 153 passed (26-12-2026, antes de la tarea 12) |
| `pytest pruebas/test_servidor.py` | 20 passed |
| `npm test` (pantallas) | 8 passed |
| Recorrido en el navegador con el servidor real, Excel del equipo y datos inventados | Cargar → Procesar → Base → 202 bloqueado → responder → regenerar (Nueva EPS «Listo») → zip de Fénix. Capturas en `capturas/` |
| `probar_ejecutable.ps1 -SinPermisos` con el ejecutable de entrega 2fc91d6 (sin `PS_LLAVE_DESARROLLO`) | 29 de 29 OK, incluida «Sin modo desarrollo» (registro fuera del repositorio: anota la clave de recuperación del equipo de prueba) |
| `probar_flujo.ps1` con el ejecutable 57fdb49 y octubre real | Ver `registros/flujo_octubre_<commit>.txt`. Conteos: 161 consultas, 37 urgencias, 18 facturadas sin historia, 3 historias sin RIPS, 2 de otro mes, 2 con fecha distinta (iguales al comparativo); 202 de 149 personas; 34 pendientes; Otras contributivo listo y su zip con la huella comprobada en la descarga; log 18832 con 17 observaciones, todas explicadas por una regla; registro.log sin ninguno de los 151 documentos |

## Diferencias del 202 de octubre

Clasificadas en `registros/202_octubre.txt` (solo conteos): ninguna diferencia sin clasificar ni error de la app. Las
diferencias son datos que lo entregado tenía sin fuente, errores de lo entregado (resultados de laboratorio que la
historia sí trae) y datos que faltan y quedan como pendiente bloqueante.

## Pendientes

| # | Qué falta | Quién |
| --- | --- | --- |
| P-09 | Cargar en Fénix un mes generado por la app: solo se comprueba en la plataforma | Puesto, con el próximo cargue real |
| P-10 | Completar con los logs 18828 a 18831 cuando lleguen | Puesto |
| D-07 | Anexo técnico de SIGIRES gestantes para hacer la tarea 8 | Puesto / ESE |
| D-05 | Registro de odontología con COP | Puesto |
| — | Cerrar el programa con la X en el equipo del puesto y confirmar que termina (en las pruebas automáticas, el cierre se hace con WM_CLOSE; ver 57fdb49) | Puesto, en la prueba de aceptación |
| — | Suites con Excel (`test_generar_202`, `test_verificacion`, `test_excel`, `test_regla_un_excel`, `test_plantillas_reales`) en una sola corrida larga antes de pasar a la fase 2 | Próxima sesión |
