"""Datos que nunca se escriben en registro.log y el filtro que los oculta antes de escribir.

Dos defensas:
1. Por nombre de campo: "contraseña=...", "documento: ...", {'nombres': '...'} -> el valor queda [OCULTO].
2. Por la forma del dato, aunque no lleve nombre: correos, claves de recuperación, números de 6 a 15 dígitos
   (documentos, teléfonos), celulares con espacios y códigos de diagnóstico CIE con punto o combinados (CIE-11_CIE-10).

Límite: un nombre de persona suelto, sin el nombre del campo, no se reconoce por su forma. Regla complementaria: el
código solo registra rutas, hojas y celdas, nunca valores de pacientes; los mensajes de error se escriben así.
"""

import logging
import re

OCULTO = "[OCULTO]"

# Campos prohibidos en el registro (y sus variantes como aparecen en el código y en los formatos).
CAMPOS_PROHIBIDOS = {
    "contraseña": ["contraseña", "contrasena", "password", "nueva"],
    "clave de recuperación": ["clave de recuperación", "clave de recuperacion", "clave_recuperacion", "recuperación", "recuperacion"],
    "documento": ["número de documento", "numero de documento", "numero_documento", "num_documento", "documento",
                  "identificación", "identificacion", "cédula", "cedula"],
    "nombres": ["nombres", "nombre", "apellidos", "apellido", "paciente"],
    "diagnóstico": ["diagnóstico", "diagnostico", "dx", "cie10", "cie-10", "cie_10"],
    "teléfono": ["teléfono", "telefono", "celular", "tel"],
    "correo": ["correo electrónico", "correo electronico", "correo", "email", "e-mail"],
}

_etiquetas = sorted({v for variantes in CAMPOS_PROHIBIDOS.values() for v in variantes}, key=len, reverse=True)
_POR_CAMPO = re.compile(
    r"(?P<campo>\b(?:" + "|".join(re.escape(e) for e in _etiquetas) + r"))(?P<sep>['\"]?\s*[:=]\s*)"
    r"(?P<valor>\"[^\"]*\"|'[^']*'|[^,;|\n}]+)",
    re.IGNORECASE,
)
_POR_FORMA = [
    re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),                                    # correo
    re.compile(r"\b[A-Z0-9]{4}(?:[- ][A-Z0-9]{4}){5}\b", re.IGNORECASE),            # clave de recuperación
    re.compile(r"\b[A-Z]{1,2}\d{2}(?:\.\d{1,2})?_[A-Z]\d{2}(?:\.\d{1,2})?\b"),        # diagnóstico CIE-11_CIE-10
    re.compile(r"\b[A-Z]\d{2}\.\d{1,2}\b"),                                         # diagnóstico CIE-10 con punto
    re.compile(r"\b3\d{2}[ -]\d{3}[ -]\d{4}\b"),                                     # celular con espacios o guiones
    re.compile(r"(?<![\d.])\d{6,15}(?![\d.])"),                                     # documento o teléfono
]


def sin_datos_personales(texto: str) -> str:
    texto = _POR_CAMPO.sub(lambda m: f"{m['campo']}{m['sep']}{OCULTO}", texto)
    for patron in _POR_FORMA:
        texto = patron.sub(OCULTO, texto)
    return texto


class FiltroDatosPersonales(logging.Filter):
    """Limpia el mensaje, sus argumentos y el detalle del error antes de que el registro se escriba."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = sin_datos_personales(record.getMessage())
        record.args = ()
        if record.exc_info:
            record.exc_text = sin_datos_personales(logging.Formatter().formatException(record.exc_info))
            record.exc_info = None
        if record.stack_info:
            record.stack_info = sin_datos_personales(record.stack_info)
        return True
