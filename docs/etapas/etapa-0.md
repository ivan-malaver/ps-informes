# Etapa 0 — Quitar riesgos

- **Estado:** **aceptada.** El administrador aceptó el funcionamiento en el equipo del puesto el 2026-12-17.
- **Fecha del informe:** 2026-12-16
- **Equipo de pruebas:** portátil de desarrollo, Windows 11 Home 10.0.26300, Excel 16 (Microsoft 365), proyecto en disco USB externo (E:).

## 1. Objetivo

Demostrar, antes de construir funciones, que todas las piezas elegidas funcionan juntas en Windows y sin internet:

- Angular, Django, el núcleo y el Excel instalado;
- empaquetadas en un ejecutable portable;
- guardando datos que sobreviven al cierre del programa;
- llenando las plantillas reales del puesto sin perder nada.

## 2. Versión entregada

| Dato | Valor |
| --- | --- |
| Ejecutable definitivo | `ps-informes\dist\Informes_PS_v0.1.0_SIN-CIFRADO_solo-validacion-etapa0\Informes_PS.exe` (rotulado el 2026-12-16: sin cifrar, solo para la validación de la etapa 0) |
| Versión del núcleo | 0.1.0 |
| Commit del código compilado | `33c455f` (sin cambios pendientes) |
| Fecha de compilación | 2026-12-16 13:23 |
| Django / Django REST Framework | 6.1.4 / 3.18.3 |
| Angular | 21.2.27 |
| Python | 3.12.10 |
| Tamaño | 60,4 MB en 4.412 archivos (carpeta completa) |
| Tiempo de compilación | 13 minutos (temporales en el disco del sistema). Antes, con todo en el disco USB: 28 a 37 minutos |
| Tiempo de arranque | 3,2 a 8,5 segundos hasta que el servidor interno responde (la primera apertura es la más lenta) |
| Dependencias exactas | `requirements.txt` y `etapa-0/registros/dependencias.txt` |

**Compilaciones anteriores conservadas** (no se borró ninguna):

| Carpeta | Qué es |
| --- | --- |
| `dist_anterior\Informes_PS_20261216_125302` | Primera compilación (núcleo intermedio, sin verificación de integridad ni base de datos). |
| `dist_anterior\Informes_PS_20261216_132311` | Compilación del commit `40a9661`. **Defectuosa:** no incluía las migraciones (error 500 al guardar). No usar. |
| `dist_anterior\Informes_PS_datos_prueba_40a9661` | Carpeta de datos de la prueba fallida, guardada como evidencia. |

## 3. Funcionalidades implementadas

| Funcionalidad | Dónde |
| --- | --- |
| Excel invisible, un trabajo a la vez, reintento si Windows rechaza el arranque, macros desactivadas al abrir, cierre garantizado aunque haya error | `nucleo/excel.py` |
| Llenado de plantillas sobre una copia (la original nunca se toca), en su mismo formato, con rechazo de celdas bloqueadas y de celdas combinadas que no son la primera del área | `nucleo/excel.py` (`llenar_plantilla`) |
| Inventario de integridad por hoja y comparación antes/después; si algo se perdió, el archivo no se entrega (`ErrorDeIntegridad`) | `nucleo/verificacion/` |
| Servidor interno solo en 127.0.0.1, con puerto libre asignado por Windows y rechazo de nombres de servidor ajenos | `apps/puesto/arranque.py`, `config/settings.py` |
| Base SQLite local con migraciones automáticas al abrir; si faltan migraciones, el arranque se detiene con un mensaje claro | `arranque.py` (`preparar_base`) |
| Perfil del puesto: guardar y recuperar | `api/models.py`, `GET/PUT /api/perfil`, pantalla «Mi puesto» |
| Carpeta de datos fuera del programa, con respaldo en `%LOCALAPPDATA%` si no hay permiso de escritura | `config/settings.py` (`_carpeta_datos`) |
| Registro de errores en `registro.log` (el ejecutable no tiene consola) | `config/settings.py` (`LOGGING`) |
| Versión, commit y fecha de compilación visibles en pantalla y en `/api/estado` | `empaquetar.ps1` → `version.json` |
| Empaquetado que conserva la compilación anterior | `empaquetado/empaquetar.ps1` |
| Prueba de aceptación del ejecutable, reutilizable en cualquier equipo | `empaquetado/probar_ejecutable.ps1` |

## 4. Archivos modificados

Historial completo con `git log`. Commits de la etapa:

| Commit | Contenido |
| --- | --- |
| `79f45b5` | Estructura inicial (etapa 0 incompleta). |
| `20148d5` | Verificación de integridad de Excel, perfil del puesto, carpeta de datos, versión de compilación, pruebas. |
| `9aabc66` | Empaquetado: solo los archivos registrados marcan la versión como modificada. |
| `40a9661` | Corrige un error de sintaxis del empaquetado y agrega la prueba de aceptación del ejecutable. |
| `33c455f` | Incluye las migraciones en el ejecutable y detiene el arranque si faltan. **Versión compilada.** |
| (este informe) | Informe, registros, captura, `requirements.txt`, README y ajustes de la prueba de aceptación. |

## 5. Pruebas ejecutadas y resultados

### 5.1 Pruebas automáticas (pytest)

Registro completo: `etapa-0/registros/pruebas_automaticas.txt`. Resultado: **54 OK y 1 marcada para decisión (xfail), en 18,5 minutos.** Después se agregó la prueba del arranque: las 7 pruebas del servidor pasan.

| Grupo | Pruebas | Resultado |
| --- | --- | --- |
| Excel básico (`test_excel.py`) | Escribir y releer; pedidos simultáneos; desde otro hilo | 3 OK |
| Libro de ejemplo en 4 formatos (`test_verificacion.py`) | Inventario exacto (2 áreas combinadas, comentario, hipervínculo, formato condicional, 3 celdas con lista, 2 fórmulas, forma, nombre definido, hoja protegida, oculta y muy oculta) en .xlsx, .xlsm, .xls y .xlsb; llenar sin perder nada en los 4; detección de pérdidas; rechazo de celda combinada; rechazo de celda bloqueada sin dejar Excel abierto | 11 OK |
| Plantillas reales del puesto (`test_plantillas_reales.py`) | 27 .xlsx, 6 .xls y 1 .xlsb de `FORMATOS`, más el .xlsm de registro diario PAI: 35 plantillas (corregido el 2026-12-17; antes decía 30 .xlsx y 38 plantillas por un error de conteo, como muestra `registros/pruebas_automaticas.txt`) | 34 OK, 1 para decisión |
| Servidor (`test_servidor.py`) | Arranque prepara la base; rechazo de nombres ajenos; estado y versión; perfil se guarda y recupera; datos inválidos rechazados; carpeta de respaldo sin permisos; rutas de pantallas | 7 OK |

### 5.2 Prueba de Excel con plantillas reales

En cada plantilla real se comprobó:

| Comprobación | Cómo | Resultado |
| --- | --- | --- |
| Apertura del archivo | Excel la abre sin diálogos y sin ejecutar macros | OK en las 35 |
| Escritura de información | Se escribe una marca en una celda libre (en hojas protegidas, en una celda desbloqueada) | OK en 34; 1 sin celdas desbloqueadas según la prueba de entonces (ver 7.1) |
| Guardado y nueva apertura | Se guarda, se vuelve a abrir y se lee la marca | OK en 34 |
| Plantilla original intacta | Huella SHA-256 antes y después | OK en las 35 |
| Hojas (nombre, visibilidad, protección) | Inventario antes/después | OK |
| Imágenes y formas | Conteo de formas (Excel) e imágenes (openpyxl) | OK |
| Listas desplegables | Celdas con validación (Excel) y validaciones (openpyxl) | OK |
| Fórmulas | Celdas con fórmula | OK |
| Formatos condicionales, comentarios, hipervínculos, nombres definidos, macros | Inventario | OK |
| Celdas combinadas | Inventario (XML / Excel) con control cruzado contra openpyxl | OK |
| Anchos de columna | openpyxl, con tolerancia de 0,1 | OK (Excel ajusta ~0,03 al guardar: menos de un píxel) |
| Formatos .xlsx / .xls / .xlsb / .xlsm | Cada uno se guarda en su propio formato | OK los 4 |

**Lo que no se midió:** el formato celda por celda (fuente, color de relleno, bordes, formato de número) no se compara uno a uno. Como quien guarda es el propio Excel, no debería cambiar, pero no está medido. Se agrega en la etapa 4, comparando las celdas que el programa escribe.

### 5.3 Prueba del ejecutable (aceptación funcional y seguridad local)

Registro: `etapa-0/registros/prueba_ejecutable.txt`. Resultado: **19 de 19 OK.**

| Prueba | Resultado |
| --- | --- |
| Arranque | OK — servidor listo en 3,7 s |
| Ventana abierta con su título | OK |
| Versión, commit y fecha de compilación | OK — 0.1.0, `33c455f`, 2026-12-16 13:23 |
| Carpeta de datos | OK — `dist\Informes_PS_datos` (portable, fuera del programa) |
| Solo escucha en 127.0.0.1 | OK |
| Sin acceso desde la red (2 direcciones del equipo) | OK — conexión rechazada |
| Rechaza nombres de servidor ajenos | OK — error 400 |
| Pantallas Angular entregadas por Django | OK |
| Guardar perfil (con «ñ») | OK |
| Excel desde el programa | OK — 7,5 s |
| Cierre al cerrar la ventana | OK |
| Puerto liberado al salir | OK |
| Sin Excel huérfano en segundo plano | OK |
| Reinicio | OK — 3,2 s |
| Datos conservados después de reiniciar | OK |
| Sin permiso de escritura junto al programa: usa `%LOCALAPPDATA%\Informes_PS\datos` | OK |
| Sin permiso de escritura: guarda en la carpeta de respaldo | OK |

**Captura:** `etapa-0/capturas/ventana_programa_datos_recuperados.png`. Es la ventana real del programa, después de reiniciar, con el perfil recuperado de la base.

**Recorrido con clics dentro de la ventana:** durante el desarrollo, el recorrido pantalla → servidor → Excel se probó con clics reales desde un navegador de pruebas conectado al servidor interno del ejecutable. Dentro de la ventana propia (WebView2) no se puede hacer clic automático: queda para la prueba manual en el puesto (sección 10).

## 6. Errores encontrados y soluciones

| # | Error | Causa | Solución |
| --- | --- | --- | --- |
| 1 | La instalación de librerías tardó 60 minutos | Disco USB mecánico con 12.787 archivos pequeños, cada uno revisado por el antivirus | Documentado. Recomendación: entorno y temporales en disco de estado sólido; la compilación bajó de 37 a 13 minutos |
| 2 | pytest mostraba «Windows fatal exception 0x800706BE/BA» | Avisos normales de Excel al cerrarse, que xlwings ya maneja | `pytest.ini` desactiva ese vigilante |
| 3 | Error 500 al pulsar «Probar Excel» | Dos Excel arrancando a la vez (0x80080005) | Un trabajo de Excel a la vez y reintento ante ese código |
| 4 | La pantalla decía «no hubo respuesta» cuando el servidor sí respondía con error | Manejo de errores incompleto | La pantalla muestra el código real y remite a `registro.log` |
| 5 | Diferencias de anchos de columna en 30 plantillas | Excel ajusta los anchos a su cuadrícula de píxeles al guardar | Tolerancia de 0,1; no es pérdida |
| 6 | Escritura rechazada en hojas protegidas | Plantillas oficiales con hojas protegidas | El programa solo escribe en celdas desbloqueadas y nunca desprotege. Una plantilla queda para decisión (7.1) |
| 7 | Dato escrito y perdido sin aviso en 2 plantillas .xls | La celda estaba dentro de un área combinada sin ser la primera | `llenar_plantilla` rechaza esas celdas e indica la celda correcta |
| 8 | El conteo de combinadas daba 30 en vez de 33 (KARDEX_DE_ADULTO_MAYOR) | La búsqueda de Excel se saltaba áreas en filas ocultas | Lectura del XML del archivo (.xlsx/.xlsm) y división por mitades (.xls/.xlsb), con control cruzado en las pruebas |
| 9 | Error 0x800A03EC al dividir rangos | pywin32 interpreta `Offset`/`Resize` con argumentos como «celda N» | Cada mitad se arma desde sus esquinas |
| 10 | Excel se cayó (servidor RPC no disponible) en 3 plantillas, de forma intermitente | No determinada del todo; coincidió con la búsqueda de Excel y con varios Excel a la vez | No volvió a ocurrir tras los cambios 3 y 8 (corrida final: 0 caídas). Se sigue vigilando |
| 11 | El ejecutable `40a9661` daba error 500 al guardar el perfil | Las migraciones no entraron al paquete: `--collect-submodules api` falla en silencio | Cada migración se incluye por nombre; el arranque se detiene si faltan; prueba nueva |
| 12 | El script de empaquetado no corría | Un comentario dentro de la línea del `if` se tragó la llave de cierre | Corregido; los scripts se revisan con el analizador de PowerShell antes de usarlos |
| 13 | La prueba de aceptación marcaba «Nariño» como distinto | PowerShell 5.1 leía la respuesta como Latin-1 (la base sí lo guardó bien) | La prueba lee las respuestas en UTF-8; scripts con BOM |
| 14 | La prueba sin permisos no pudo ni abrir el programa | El bloqueo de permisos era demasiado amplio | Se bloquea solo crear archivos y carpetas junto al programa (caso real) |
| 15 | La primera captura salió con otra ventana del escritorio | Windows no deja traer una ventana al frente desde un script | Captura borrada; se usa `PrintWindow`, que dibuja la ventana del programa aunque esté tapada |
| 16 | openpyxl tardó más de 10 minutos con el .xlsm de 1,3 MB | Carga completa del libro | El control cruzado con openpyxl se hace solo con archivos de menos de 1 MB; la verificación por Excel cubre a todos |

## 7. Pendientes

### 7.1 Decisiones del administrador

- **OBSERVATORIO_VIH_NARIÑO.xls (cerrado el 2026-12-17: se usa la plantilla original tal como está):** corrección del 2026-12-17. La hoja «IDENTIFICACIÓN» **sí** tiene celdas desbloqueadas: sus 6 campos, que ya vienen diligenciados. Las hojas de datos tienen 4.032, 1.476 y 360 celdas desbloqueadas. La prueba solo miraba la primera hoja y solo buscaba celdas vacías; ya se corrigió, y la plantilla pasa con 0 diferencias sin quitarle la protección. Las tres opciones y la recomendación están en `docs/requerimientos/inventario-formatos.md`. El programa nunca la desprotegerá por su cuenta.

### 7.2 Pruebas pendientes

- ~~Aceptación en un equipo real del puesto~~: aceptada por el administrador el 2026-12-17.
- Comparar el formato celda por celda (fuente, relleno, bordes, formato de número) en las celdas escritas (etapa 4).

### 7.3 Pendientes técnicos ya conocidos (no son de la etapa 0)

| Pendiente | Cuándo |
| --- | --- |
| Cifrar la base local (SQLCipher) antes de guardar datos de pacientes | Fase 1, antes de cargar datos reales |
| Clave de sesión entre la ventana y el servidor interno | Etapa 5 |
| Usuarios y roles locales | Etapa 5 |
| Instalador (Inno Setup) y certificado de firma de código | Etapa 5 |
| Reducir los 4.412 archivos del paquete (traducciones de Django que no se usan) para abrir más rápido desde USB | Etapa 5 |
| La ventana abre desplazada hacia abajo, con el cursor en «Jefe o encargado» | Etapa 5 (pantallas) |
| Documentos solicitados que van con la fase 1: inventario de los 42 documentos (hecho: `docs/requerimientos/inventario-formatos.md`), matriz de licencias, diseño del intercambio seguro, modelo y diccionario de datos, licenciamiento y actualizaciones | Antes de la etapa 1 |

## 8. Criterios de aceptación de la etapa 0

| Criterio | Estado |
| --- | --- |
| Dependencias instaladas y registradas | Cumplido |
| Angular y Django se comunican dentro del ejecutable | Cumplido |
| El núcleo llena las plantillas reales sin perder elementos, en .xlsx, .xls, .xlsb y .xlsm | Cumplido (36 de 36 desde la etapa 0.1: las 35 de la etapa 0 más el .ods de productividad; Observatorio VIH con la plantilla original, por decisión del administrador) |
| Los datos se guardan, sobreviven al cierre y se recuperan al reabrir | Cumplido |
| Carpeta de datos fuera del programa y respaldo sin permisos | Cumplido |
| Solo 127.0.0.1, sin acceso desde la red, puerto y procesos cerrados al salir | Cumplido |
| Ejecutable con versión, commit y fecha identificables | Cumplido |
| Errores, soluciones y resultados registrados | Cumplido (este informe) |
| **Funciona en un equipo real del puesto** | **Cumplido** (aceptado por el administrador, 2026-12-17) |

## 9. Regla obligatoria: un Excel a la vez

Esta regla **no es una recomendación de uso: es un requisito del programa**, y el código la garantiza.

- **Evidencia** (prueba de resistencia del 2026-12-16, `docs/etapas/etapa-0.1.md`): sin la regla, con 2, 4 u 8 Excel simultáneos falla el **50 %** de las aperturas (0x80080005 y 0x800706BA) y Office registra 65 avisos de «Excel no se inició correctamente la última vez». Con la regla: 0 fallos en 150 aperturas y 0 avisos propios.
- **Cómo se garantiza:**
  1. Todo acceso a Excel pasa por `nucleo.excel.excel()`, que toma dos candados explícitos antes de abrir Excel:
     - `threading.Lock` entre los hilos del programa;
     - un candado de Windows con nombre (`Local\InformesPS-UnExcelALaVez`) entre procesos de la misma sesión: otra copia del programa abierta o el consolidador en el mismo equipo.
  2. La prueba `test_nadie_abre_excel_fuera_del_nucleo` falla si algún archivo de `nucleo/`, `apps/` o `pruebas/` abre Excel por su cuenta. La única excepción es el modo «sin regla» de la prueba de resistencia.
  3. `test_varios_procesos_a_la_vez_no_fallan` comprueba que tres procesos pidiendo Excel al mismo tiempo terminan sin errores.
- **Para el generador de formatos (etapa 2) y el consolidador:** deben llenar y verificar los libros solo con `llenar_plantilla()` / `excel()`. Para varios formatos se hace una fila de trabajos, nunca hilos o procesos que abran Excel en paralelo.

## 10. Instalación y prueba en otro equipo Windows

### Requisitos

- Windows 10 u 11 de 64 bits.
- Microsoft Excel de escritorio instalado y activado. **Antes de la primera vez, abrir Excel a mano una vez** en ese equipo y cerrar cualquier aviso de activación o de bienvenida.
- Unos 100 MB libres.
- Permiso de TI para ejecutar programas no firmados (hasta la etapa 5 no hay certificado de firma).

### Copiar el programa

> **Versión 0.1.0 SIN CIFRADO.** Solo sirve para esta validación. No se usa con datos de pacientes. Se rotuló el 2026-12-16 y queda reemplazada por la 0.2.0 (base cifrada) el día en que esta se entregue al puesto; esa fecha se anota en `docs/etapas/etapa-0.1.md`. La carpeta trae el aviso `LEAME_VERSION_0.1.0_SIN_CIFRADO.txt`.

1. Copiar **solo** la carpeta `ps-informes\dist\Informes_PS_v0.1.0_SIN-CIFRADO_solo-validacion-etapa0\`, completa, a la USB del puesto (de preferencia una USB 3 de estado sólido) o a una carpeta del equipo. Se puede renombrar como `Informes_PS` al copiarla.
   - **No copiar** `dist\Informes_PS_datos\`: tiene los datos de las pruebas de desarrollo.
2. Copiar también `ps-informes\empaquetado\probar_ejecutable.ps1` a la misma USB.

### Abrir

1. Doble clic en `Informes_PS.exe`.
2. Si Windows muestra «Windows protegió su PC»: «Más información» → «Ejecutar de todas formas». Ocurre porque el programa aún no está firmado. TI también puede autorizarlo.
3. La primera apertura tarda unos segundos más, porque crea la carpeta de datos `Informes_PS_datos\` al lado de la carpeta del programa.

### Prueba automática (5 minutos)

En PowerShell, desde la USB (ajustar la letra de la unidad):

```powershell
powershell -ExecutionPolicy Bypass -File D:\probar_ejecutable.ps1 -Programa "D:\Informes_PS" -SinPermisos
```

Al final dice cuántas pruebas pasaron y deja el registro `prueba_ejecutable_<fecha>.txt` junto al script. Ese archivo se envía al administrador.

### Prueba manual (5 minutos), con clics dentro de la ventana

- [ ] El programa abre y muestra la versión 0.1.0, el commit `33c455f` y la carpeta de datos.
- [ ] En «Mi puesto», llenar los datos reales del puesto y pulsar «Guardar». Aparece «Datos del puesto guardados.».
- [ ] Pulsar «Probar Excel». Después de unos segundos aparece «Excel funcionó» con la ruta del archivo; ese archivo abre en Excel.
- [ ] Cerrar el programa con la X y volver a abrirlo: los datos del puesto siguen ahí.
- [ ] Con el programa cerrado, en el Administrador de tareas no queda «Informes_PS» ni un «Microsoft Excel» que nadie abrió.
- [ ] Si algo falla: enviar `Informes_PS_datos\registro.log` al administrador.

Cuando la prueba automática y la manual salgan bien en el equipo del puesto, la etapa 0 queda aceptada.
