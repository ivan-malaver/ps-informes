# Cómo funciona el programa del puesto en el equipo, sin internet

## Resumen

El programa del puesto es una sola carpeta con `Informes_PS.exe`. Al abrirlo se encienden dentro del mismo equipo dos piezas:

1. el **servidor interno**, hecho con Django;
2. una **ventana** que muestra las pantallas hechas con Angular.

Las pantallas le piden cosas al servidor interno y el servidor le da órdenes al núcleo y al Excel instalado. Nada sale del equipo y nada necesita internet.

```
Informes_PS.exe
 ├─ arranque.py ──► enciende waitress en 127.0.0.1:<puerto libre>
 │                   └─ Django + Django REST Framework (servidor interno)
 │                        ├─ /api/...   → núcleo (nucleo/) → Excel instalado (xlwings)
 │                        └─ /...       → archivos de Angular ya compilados (index.html, .js, .css)
 └─ pywebview ──────► ventana de Windows (motor Edge WebView2) que abre http://127.0.0.1:<puerto>/
```

## Las piezas

| Pieza | Qué hace | Detalle |
| --- | --- | --- |
| `apps/puesto/arranque.py` | Punto de entrada del programa | Enciende el servidor interno en un hilo y abre la ventana. Al cerrar la ventana termina todo. |
| waitress | Servidor web pequeño, escrito solo en Python | Escucha **solo en 127.0.0.1**: ningún otro equipo de la red puede entrar. El puerto lo asigna Windows al abrir (puerto 0), así no choca con otros programas. |
| Django + Django REST Framework | Servidor interno | Atiende `/api/...` y entrega los archivos de las pantallas. |
| Angular | Pantallas | Se compila **una sola vez en el computador de desarrollo** (`npm run build`). En el puesto solo viajan archivos estáticos (`index.html`, `.js`, `.css`). El puesto no necesita Node ni Angular. |
| pywebview | Ventana del programa | Usa el motor WebView2 de Microsoft Edge, que ya viene en Windows 10 y 11. No abre el navegador del usuario. |
| núcleo (`nucleo/`) | Lógica de negocio | Python puro, no conoce Django. |
| Excel instalado | Llenado de plantillas | Lo maneja xlwings. Ver `docs/arquitectura/excel.md`. |

## Cómo se comunican las pantallas y el servidor

- Las pantallas y el servidor están en el mismo origen (`http://127.0.0.1:<puerto>`). Por eso las pantallas llaman rutas relativas (`fetch('/api/estado')`) sin configurar direcciones ni permisos entre dominios.
- Cualquier ruta que no sea `/api/...` ni un archivo existente devuelve `index.html`, para que Angular maneje sus propias rutas (`/mi-puesto`, `/cargar`, etc.).
- Las respuestas de la puerta de comunicación son JSON. Si hay error, el servidor responde con un código HTTP de error y las pantallas lo muestran tal cual, sin ocultarlo.

**Pendiente de la etapa 5:** una clave de sesión generada al abrir, que solo conoce la ventana. Así ni siquiera otro programa del mismo equipo puede usar la puerta de comunicación. Hasta entonces no se cargan datos reales.

## Dónde quedan los datos de cada puesto

Los datos van **fuera de la carpeta del programa**. Así, reemplazar o actualizar el programa nunca toca la información. El orden de elección (`config/settings.py`, función `_carpeta_datos`) es:

1. La variable de entorno `PS_DATOS`, si está definida (soporte o instalaciones especiales).
2. **Portable:** `Informes_PS_datos\`, al lado de la carpeta `Informes_PS\` (no adentro):
   ```
   USB\
    ├─ Informes_PS\          ← programa: se puede reemplazar completo
    └─ Informes_PS_datos\    ← datos del puesto: base local, registro.log, archivos generados
   ```
3. **Si ahí no se puede escribir** (USB protegida contra escritura, carpeta de Archivos de programa): `%LOCALAPPDATA%\Informes_PS\datos`. La pantalla muestra cuál se está usando y por qué.

En la carpeta de datos quedan:
- `puesto.sqlite3`: la base local, que se crea y se actualiza sola al abrir el programa (migraciones);
- `registro.log`: los errores, porque el `.exe` no tiene consola;
- los archivos que el programa genera.

Cada puesto tiene su propia carpeta de datos. El consolidador de la ESE nunca se conecta al puesto: recibe paquetes cifrados que el puesto genera cuando quiere, así que no hay dependencia de conexión entre ellos.

**Pendiente (fase 1):** cifrar `puesto.sqlite3` con SQLCipher antes de guardar datos de pacientes. Hoy solo guarda el perfil del puesto.

## Versión del programa

El empaquetado graba `version.json` dentro del programa con la versión del núcleo, el commit de Git, la fecha de compilación y las versiones de Django y Angular. La pantalla principal y `GET /api/estado` los muestran. Si se compiló con cambios sin commit, el commit aparece marcado como `-con-cambios-sin-commit`.

## Distribución para Windows

| Forma | Cómo se genera | Para quién |
| --- | --- | --- |
| Portable | `empaquetado\empaquetar.ps1` → `dist\Informes_PS\` (carpeta completa) | Se copia a una USB o a cualquier carpeta y se abre con doble clic. No pide permisos de administrador. |
| Instalador | Inno Setup sobre la misma carpeta (pendiente, etapa 5) | Para equipos administrados por TI. |

**Requisitos del equipo:**
- Windows 10 u 11 de 64 bits.
- Microsoft Excel de escritorio instalado y activado. Excel de la web no sirve.
- WebView2: viene con Windows 11. En Windows 10 llega con las actualizaciones de Edge.
- Unos 300 MB libres.
- Permiso de TI para ejecutar el programa.

**Recomendación por la etapa 0:** la carpeta portable tiene miles de archivos pequeños. En un disco USB mecánico, como el E: de desarrollo, abre lento. Para la USB del puesto conviene una memoria USB 3 de estado sólido, o usar el instalador.

## Desarrollo

```powershell
.\.venv\Scripts\python apps\puesto\arranque.py      # abre el programa con las pantallas ya compiladas
npm --prefix apps\puesto\pantallas run build        # recompila las pantallas después de cambiarlas
```
