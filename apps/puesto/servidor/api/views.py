from datetime import datetime

import django
from django.conf import settings
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

import nucleo
from nucleo.excel import escribir_celdas

from .models import PerfilPuesto


class PerfilSerializer(serializers.ModelSerializer):
    class Meta:
        model = PerfilPuesto
        exclude = ["id"]
        read_only_fields = ["actualizado"]


@api_view(["GET"])
def estado(request):
    return Response({
        "version": nucleo.VERSION,
        "django": django.get_version(),
        "compilacion": settings.COMPILACION,
        "datos": str(settings.DATOS_DIR),
        "datos_modo": settings.DATOS_MODO,
    })


@api_view(["GET", "PUT"])
def perfil(request):
    registro = PerfilPuesto.unico()
    if request.method == "PUT":
        serializer = PerfilSerializer(registro, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
    return Response(PerfilSerializer(registro).data)


@api_view(["POST"])
def prueba_excel(request):
    """Etapa 0: comprueba que el programa puede manejar el Excel del equipo."""
    ruta = escribir_celdas(
        settings.DATOS_DIR / "prueba_excel.xlsx",
        {"A1": "Prueba del Asistente de Informes", "A2": datetime.now().strftime("%Y-%m-%d %H:%M")},
    )
    return Response({"archivo": str(ruta)})
