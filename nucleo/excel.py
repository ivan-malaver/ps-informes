"""Escritura en Excel a través del Excel instalado: así se conservan listas, macros, imágenes y comentarios."""

import shutil
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import pythoncom
import pywintypes
import win32api
import win32event
import xlwings as xw

FORZAR_MACROS_DESACTIVADAS = 3  # msoAutomationSecurityForceDisable: abrir una plantilla nunca ejecuta sus macros
FALLO_AL_ARRANCAR = -2146959355  # 0x80080005 CO_E_SERVER_EXEC_FAILURE
LARGO_MAXIMO_RUTA_EXCEL = 218
# REGLA OBLIGATORIA: un Excel a la vez. Sin ella, con 2 a 8 simultáneos falla el 50 % de las aperturas
# (docs/etapas/etapa-0.1.md). Todo acceso a Excel pasa por excel(); una prueba impide abrir Excel en otro sitio.
_UN_EXCEL_A_LA_VEZ = threading.Lock()  # entre hilos de este programa
_NOMBRE_CANDADO_WINDOWS = "Local\\InformesPS-UnExcelALaVez"  # entre procesos de la sesión: otra copia del programa, el consolidador


@contextmanager
def _candado_windows():
    candado = win32event.CreateMutex(None, False, _NOMBRE_CANDADO_WINDOWS)
    try:
        win32event.WaitForSingleObject(candado, win32event.INFINITE)  # WAIT_ABANDONED también entrega el candado
        try:
            yield
        finally:
            win32event.ReleaseMutex(candado)
    finally:
        win32api.CloseHandle(candado)


@contextmanager
def excel():
    """Excel invisible y sin diálogos, cerrado siempre al terminar. Los pedidos simultáneos, de este u otro programa, esperan su turno."""
    with _UN_EXCEL_A_LA_VEZ, _candado_windows():
        yield from _abrir_excel()


def _arrancar(intentos=4):
    for intento in range(intentos):
        try:
            return xw.App(visible=False, add_book=False)
        except pywintypes.com_error as e:
            # Otro programa arrancando Excel en el mismo instante: se espera y se reintenta.
            if e.hresult != FALLO_AL_ARRANCAR or intento == intentos - 1:
                raise
            time.sleep(3)


_com_iniciado = threading.local()


def _abrir_excel():
    # Cada hilo que maneja Excel debe iniciar COM, si no Excel falla sin avisar. Se inicia una vez por hilo y nunca se
    # cierra: con CoUninitialize al salir, los objetos de Excel que el código que llamó aún tenía quedaban sueltos y la
    # siguiente apertura caía con «access violation» ante cualquier error de Excel (experimento del 2026-12-25).
    if not getattr(_com_iniciado, "si", False):
        pythoncom.CoInitialize()
        _com_iniciado.si = True
    app = _arrancar()
    try:
        app.display_alerts = False
        app.api.AutomationSecurity = FORZAR_MACROS_DESACTIVADAS
        yield app
    finally:
        app.quit()


def escribir_celdas(ruta_salida: Path, celdas: dict) -> Path:
    """Crea un libro nuevo, escribe {"A1": valor, ...} y lo guarda en ruta_salida."""
    ruta_salida = Path(ruta_salida).resolve()
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    with excel() as app:
        libro = app.books.add()
        for ref, valor in celdas.items():
            libro.sheets[0].range(ref).value = valor
        libro.save(str(ruta_salida))
        libro.close()
    return ruta_salida


def _direccion_del_bloque(ref: str, filas: list[list]) -> str:
    from nucleo.verificacion.celdas import _letras, _partir

    fila, columna = _partir(ref)
    return f"{ref}:{_letras(columna + len(filas[0]) - 1)}{fila + len(filas) - 1}"


def _celdas_del_bloque(ref: str, filas: list[list]) -> set[str]:
    from nucleo.verificacion.celdas import _letras, _partir

    fila, columna = _partir(ref)
    return {f"{_letras(columna + j)}{fila + i}" for i, valores in enumerate(filas) for j in range(len(valores))}


def llenar_plantilla(plantilla: Path, ruta_salida: Path, valores: dict) -> Path:
    """Copia la plantilla oficial (nunca la modifica), escribe {hoja: {"A1": valor}} en la copia, en su mismo formato,
    y verifica que no se perdió nada. Si algo cambió lanza ErrorDeIntegridad y el archivo no se debe entregar.
    Un valor puede ser un bloque: {"A5": [[...], [...]]} escribe esas filas de una vez desde A5. Un texto que empieza
    con ' queda como texto (Excel no lo vuelve fecha ni número) sin cambiar el formato de la celda."""
    from nucleo.verificacion import verificar  # aquí para evitar la importación circular (verificacion usa excel())

    ruta_salida = Path(ruta_salida).resolve()
    if ruta_salida.suffix.lower() != Path(plantilla).suffix.lower():
        raise ValueError("La salida debe tener la misma extensión que la plantilla")
    # Excel no abre archivos cuya ruta completa pasa de 218 caracteres y solo responde «Error en el método Open».
    if len(str(ruta_salida)) > LARGO_MAXIMO_RUTA_EXCEL:
        raise ValueError(f"La carpeta de datos está en una ruta muy larga para Excel ({len(str(ruta_salida))} caracteres; "
                         f"máximo {LARGO_MAXIMO_RUTA_EXCEL}). Mueva el programa y su carpeta de datos a una carpeta más corta, "
                         "por ejemplo C:\\Informes_PS.")
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(plantilla, ruta_salida)
    with excel() as app:
        libro = app.books.open(str(ruta_salida), update_links=False)
        try:
            for hoja, celdas in valores.items():
                for ref, valor in celdas.items():
                    bloque = isinstance(valor, list)
                    if bloque and len({len(f) for f in valor}) != 1:
                        raise ValueError(f"El bloque de {hoja}!{ref} debe tener todas las filas del mismo largo")
                    # El rango del bloque se pide por su dirección ("A2:DQ5"), no con resize(): en la segunda apertura
                    # de Excel del mismo programa, resize() apunta al Excel anterior, ya cerrado, y tumba el proceso.
                    rango = libro.sheets[hoja].range(_direccion_del_bloque(ref, valor) if bloque else ref)
                    # Nunca se desprotege una plantilla oficial: se avisa para que el administrador decida.
                    # En un rango, Locked es None si hay celdas bloqueadas y desbloqueadas mezcladas.
                    if libro.sheets[hoja].api.ProtectContents and rango.api.Locked is not False:
                        raise PermissionError(f"La celda {hoja}!{ref} está bloqueada en una hoja protegida de {Path(plantilla).name}")
                    if bloque and rango.api.MergeCells is not False:
                        raise ValueError(f"El bloque de {hoja}!{ref} toca un área combinada")
                    # Excel descarta sin avisar lo escrito en una celda combinada que no es la primera del área.
                    if not bloque and rango.api.MergeCells and rango.api.MergeArea.Cells(1, 1).Address != rango.api.Address:
                        primera = rango.api.MergeArea.Cells(1, 1).Address.replace("$", "")
                        raise ValueError(f"La celda {hoja}!{ref} está dentro de un área combinada: se debe escribir en {primera}")
                    formato = rango.api.NumberFormat  # None en un bloque con formatos mezclados: lo revisa verificar()
                    rango.value = valor
                    if formato is not None and rango.api.NumberFormat != formato:  # Excel pone formato de fecha al escribir una fecha
                        rango.api.NumberFormat = formato
            libro.save()  # guardar en sitio conserva el formato original (.xls, .xlsx, .xlsm, .xlsb)
        finally:
            libro.close()
    escritas = {hoja: set().union(*(_celdas_del_bloque(r, v) if isinstance(v, list) else {r} for r, v in celdas.items()))
                for hoja, celdas in valores.items()}
    verificar(plantilla, ruta_salida, escritas)
    return ruta_salida
