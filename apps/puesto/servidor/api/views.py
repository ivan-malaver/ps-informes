from datetime import datetime

from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response

import nucleo
from nucleo.excel import escribir_celdas


@api_view(["GET"])
def estado(request):
    return Response({"version": nucleo.VERSION, "datos": str(settings.DATOS_DIR)})


@api_view(["POST"])
def prueba_excel(request):
    """Etapa 0: comprueba que el programa puede manejar el Excel del equipo."""
    ruta = escribir_celdas(
        settings.DATOS_DIR / "prueba_excel.xlsx",
        {"A1": "Prueba del Asistente de Informes", "A2": datetime.now().strftime("%Y-%m-%d %H:%M")},
    )
    return Response({"archivo": str(ruta)})
