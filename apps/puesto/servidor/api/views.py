from datetime import datetime

import django
from django.conf import settings
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

import nucleo
from basecifrada import desbloqueada, llave_activa
from nucleo.cifrado import LlaveIncorrecta, abrir_llavero, cambiar_contrasena, crear_llavero
from nucleo.excel import escribir_celdas

from .base_local import abrir_base, esperar_tras_fallo, llave_desarrollo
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
        "modo_desarrollo": llave_desarrollo() is not None,
    })


@api_view(["GET"])
def llave(request):
    return Response({"existe": settings.LLAVERO.exists() or llave_desarrollo() is not None, "desbloqueada": desbloqueada()})


@api_view(["POST"])
def llave_crear(request):
    """Primera vez: crea la contraseña. Devuelve la clave de recuperación, que se muestra una sola vez."""
    if settings.LLAVERO.exists():
        return Response({"detail": "La contraseña ya fue creada."}, status=409)
    try:
        nueva, recuperacion = crear_llavero(settings.LLAVERO, request.data.get("contrasena", ""))
    except ValueError as e:
        return Response({"detail": str(e)}, status=400)
    abrir_base(nueva)
    return Response({"recuperacion": recuperacion}, status=201)


@api_view(["POST"])
def llave_abrir(request):
    """Abre la base con la contraseña o con la clave de recuperación."""
    if not settings.LLAVERO.exists():
        return Response({"detail": "Todavía no se ha creado la contraseña."}, status=409)
    try:
        abierta = abrir_llavero(settings.LLAVERO, contrasena=request.data.get("contrasena"), recuperacion=request.data.get("recuperacion"))
    except (LlaveIncorrecta, TypeError):
        esperar_tras_fallo()
        return Response({"detail": "Contraseña o clave de recuperación incorrecta."}, status=401)
    abrir_base(abierta)
    return Response({"desbloqueada": True})


@api_view(["POST"])
def llave_cambiar(request):
    if not desbloqueada():
        return Response({"detail": "La base está bloqueada: escriba la contraseña."}, status=423)
    try:
        cambiar_contrasena(settings.LLAVERO, llave_activa(), request.data.get("nueva", ""))
    except ValueError as e:
        return Response({"detail": str(e)}, status=400)
    return Response({"cambiada": True})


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
