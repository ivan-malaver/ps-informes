# Piloto en el Puesto de Salud Nariño

- **Puesto:** Puesto de Salud Nariño · código de habilitación 254830299025 · ESE Hospital Universitario de La Samaritana.
- **Versión desplegada:** 0.2.0, commit `9436120`, compilada el 2026-12-17 19:08 (Django 6.1.4, Angular 21.2.27). Es la primera versión con la base local cifrada y reemplaza a la 0.1.0 (sin cifrado, solo para validar).
- **Forma:** carpeta portable `PILOTO_PS_NARINO\Informes_PS\` (simula la USB del puesto). Los datos quedan en `PILOTO_PS_NARINO\Informes_PS_datos\`, al lado del programa.
- **Fecha de despliegue:** 2026-12-17. Actualizado el mismo día con el commit `ff786dc` (pantallas en una sola vista, menú lateral y colores de La Samaritana; mismo núcleo, los datos y la contraseña se conservan).

## Qué se prueba en esta fase del piloto

El piloto prueba lo que hoy hace el programa (etapas 0 y 0.1). **Todavía no genera los formatos del mes**: eso empieza en la etapa 1, con los cinco formatos de noviembre (`docs/plan-de-trabajo.md`).

| Función | Estado |
| --- | --- |
| Abrir con doble clic, sin internet, solo en el equipo (127.0.0.1) | Lista |
| Contraseña del puesto y clave de recuperación; base cifrada en disco | Lista |
| Datos del puesto (perfil) que se conservan al cerrar y abrir | Lista |
| Excel del puesto funciona desde el programa («Probar Excel») | Lista |
| Registro de errores sin contraseñas ni datos personales | Lista |
| Llenar las 36 plantillas sin perder nada | Probado en desarrollo con las plantillas reales; las pantallas para usarlo llegan con la etapa 1 |
| Cargar RIPS, historias y agenda; generar formatos, TXT del 202 y la entrega | Etapas 1 en adelante |

## Prueba de aceptación automática (antes del despliegue)

Sobre una copia desechable del mismo ejecutable, en el equipo de desarrollo: **27 de 27 OK** (`registros/prueba_ejecutable_0.2.0_9436120.txt`). La primera corrida falló en «crear contraseña» por un error del script de prueba, no del programa: el cuerpo de la petición se enviaba como `Object[]` y no como bytes. Se corrigió el script y la segunda corrida dio 27 de 27.

## Primera apertura real (la hace la responsable del puesto)

1. Abrir Excel a mano una vez en el equipo y cerrar cualquier aviso de activación.
2. Doble clic en `Informes_PS\Informes_PS.exe`. Si Windows dice «Windows protegió su PC»: «Más información» → «Ejecutar de todas formas» (el programa todavía no está firmado).
3. **Crear la contraseña del puesto** (mínimo 10 caracteres).
4. **Anotar la clave de recuperación** que aparece. Se muestra **una sola vez**. Es la única forma de abrir los datos si se olvida la contraseña. Guardarla en papel, en un lugar seguro, y entregar una copia al administrador.
5. En «Mi puesto», llenar los datos reales y pulsar «Guardar».
6. Pulsar «Probar Excel»: debe decir «Excel funcionó».
7. Cerrar con la X, volver a abrir, escribir la contraseña: los datos siguen ahí.
8. Con el programa cerrado, en el Administrador de tareas no queda «Informes_PS» ni un Excel que nadie abrió.

## Lista de verificación del piloto

| # | Comprobación | Resultado | Observación |
| --- | --- | --- | --- |
| 1 | Abre con doble clic | | |
| 2 | Muestra versión 0.2.0 y commit 9436120 | | |
| 3 | Pide crear contraseña la primera vez | | |
| 4 | Clave de recuperación anotada y guardada | | |
| 5 | Datos del puesto guardados | | |
| 6 | «Probar Excel» funciona | | |
| 7 | Al reabrir pide la contraseña y conserva los datos | | |
| 8 | Una contraseña equivocada no abre | | |
| 9 | No quedan procesos abiertos al cerrar | | |

Si algo falla: enviar `Informes_PS_datos\registro.log` al administrador. No envíe la contraseña ni la clave de recuperación.

## Reglas del piloto

- No cargar datos de pacientes hasta la etapa 1 y su revisión.
- No copiar la carpeta `Informes_PS_datos\` a otros equipos ni a correos.
- No correr `probar_ejecutable.ps1` sobre la carpeta del piloto: crearía una contraseña de prueba. Ese script es solo para copias de prueba.
