"""Escritura en Excel a través del Excel instalado: así se conservan listas, macros, imágenes y comentarios."""

from pathlib import Path

import pythoncom
import xlwings as xw


def escribir_celdas(ruta_salida: Path, celdas: dict) -> Path:
    """Crea un libro nuevo, escribe {"A1": valor, ...} y lo guarda en ruta_salida."""
    ruta_salida = Path(ruta_salida).resolve()
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    pythoncom.CoInitialize()  # cada hilo que maneja Excel debe iniciar COM, si no Excel falla sin avisar
    try:
        app = xw.App(visible=False, add_book=False)
        try:
            libro = app.books.add()
            hoja = libro.sheets[0]
            for ref, valor in celdas.items():
                hoja.range(ref).value = valor
            libro.save(str(ruta_salida))
            libro.close()
        finally:
            app.quit()
    finally:
        pythoncom.CoUninitialize()
    return ruta_salida
