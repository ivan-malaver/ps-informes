import io
import re
import zipfile
from datetime import datetime
from pathlib import Path

import django
from django.conf import settings
from django.db import transaction
from rest_framework import serializers
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

import nucleo
from basecifrada import desbloqueada, llave_activa
from nucleo.cifrado import LlaveIncorrecta, abrir_llavero, cambiar_contrasena, crear_llavero
from nucleo.base_mes import armar_base
from nucleo.excel import escribir_celdas
from nucleo.historias import leer_historias
from nucleo.logs import explicar, leer_log
from nucleo.perfil import cargar_perfil
from nucleo.reglas import cargar_reglas
from nucleo.rips import leer_rips

from .archivos import guardar_original, huella, leer_original
from .base_local import abrir_base, esperar_tras_fallo, llave_desarrollo
from .models import Atencion, Carga, Hallazgo, PerfilPuesto, Periodo, ReglaCandidata

_RIPS = re.compile(r"^(AC|AP|US|AF|CT|AT|AM|AN|AU|AH)\d{6}\.txt$", re.IGNORECASE)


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


# --- Tarea 10: periodo, cargas y base del mes ---

def _sin_periodo():
    return Response({"detail": "Primero escoja el mes de trabajo."}, status=409)


def _periodo_json(periodo: Periodo) -> dict:
    return {"anio": periodo.anio, "mes": periodo.mes, "estado": periodo.estado}


@api_view(["POST"])
def periodos(request):
    try:
        anio, mes = int(request.data.get("anio")), int(request.data.get("mes"))
    except (TypeError, ValueError):
        anio = mes = 0
    if not (2020 <= anio <= 2100 and 1 <= mes <= 12):
        return Response({"detail": "Escriba el año (por ejemplo 2026) y el mes (1 a 12)."}, status=400)
    periodo, _ = Periodo.objects.get_or_create(anio=anio, mes=mes)
    periodo.save()  # queda como el activo
    return Response(_periodo_json(periodo), status=201)


@api_view(["GET"])
def periodo(request):
    activo = Periodo.activo()
    return Response(_periodo_json(activo) if activo else None)


def _tipo(nombre: str, contenido: bytes) -> str | None:
    """rips, historias o None (no reconocido), por el nombre y, en un zip, por lo que trae."""
    if nombre.lower().endswith(".pdf"):
        return "historias"
    if _RIPS.match(nombre):
        return "rips"
    if nombre.lower().endswith(".zip"):
        try:
            with zipfile.ZipFile(io.BytesIO(contenido)) as z:
                nombres = [Path(n).name for n in z.namelist()]
        except zipfile.BadZipFile:
            return None
        if any(n.lower().endswith(".pdf") for n in nombres):
            return "historias"
        if any(_RIPS.match(n) for n in nombres):
            return "rips"
    return None


@api_view(["GET", "POST"])
@parser_classes([MultiPartParser])
def cargas(request):
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    if request.method == "POST":
        resultado = []
        for archivo in request.FILES.getlist("archivos"):
            contenido, nombre = archivo.read(), Path(archivo.name).name
            tipo = _tipo(nombre, contenido)
            if tipo is None:
                resultado.append({"nombre": nombre, "reconocido": False,
                                  "detalle": "No es un RIPS ni una historia clínica. Revise que sea el archivo correcto."})
                continue
            if activo.cargas.filter(huella=huella(contenido)).exists():
                resultado.append({"nombre": nombre, "reconocido": True, "tipo": tipo, "ya_cargado": True})
                continue
            ruta = guardar_original(contenido, activo.anio, activo.mes, nombre)
            Carga.objects.create(periodo=activo, tipo=tipo, nombre=nombre, huella=huella(contenido), ruta=str(ruta))
            resultado.append({"nombre": nombre, "reconocido": True, "tipo": tipo, "ya_cargado": False})
        return Response({"archivos": resultado}, status=201)
    return Response([{"nombre": c.nombre, "tipo": c.tipo, "fecha": c.fecha.strftime("%Y-%m-%d %H:%M")}
                     for c in activo.cargas.order_by("fecha", "id")])


def _perfil_del_puesto() -> dict:
    perfiles = sorted((Path(settings.DATOS_DIR) / "config" / "puestos").glob("*.yaml"))
    if len(perfiles) != 1:
        raise ValueError("Falta el perfil del puesto en la carpeta de datos (config/puestos)." if not perfiles else
                         "Hay más de un perfil de puesto en la carpeta de datos (config/puestos): deje solo uno.")
    return cargar_perfil(perfiles[0])


@api_view(["POST"])
def procesar(request):
    """Lee los originales del mes (descifrados solo en memoria), arma la base y reemplaza la anterior del periodo."""
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    try:
        perfil = _perfil_del_puesto()
    except ValueError as e:
        return Response({"detail": str(e)}, status=409)
    originales = {"rips": {}, "historias": {}}
    for carga in activo.cargas.all():
        originales[carga.tipo][carga.nombre] = leer_original(Path(carga.ruta))
    if not originales["rips"]:
        return Response({"detail": "Faltan los RIPS del mes. Pídalos a facturación y cárguelos."}, status=409)
    rips = leer_rips(originales["rips"])
    historias = leer_historias(originales["historias"], activo.anio, activo.mes)
    base_mes = armar_base(rips, historias, activo.anio, activo.mes, perfil)
    with transaction.atomic():
        activo.atenciones.all().delete()
        activo.hallazgos.all().delete()
        Atencion.objects.bulk_create(
            Atencion(periodo=activo, documento=p.documento, datos={
                "tipo_documento": p.tipo_documento, "documento": p.documento, "apellido1": p.apellido1,
                "apellido2": p.apellido2, "nombre1": p.nombre1, "nombre2": p.nombre2, "sexo": p.sexo,
                "nacimiento": p.nacimiento, "entidad": p.entidad, "regimen": p.regimen, "grupo_eps": p.grupo_eps,
                "curso_vida": p.curso_vida, "fecha": a.fecha, "codigo": a.codigo, "factura": a.factura,
                "con_historia": a.historia is not None})
            for p in base_mes.personas for a in p.atenciones)
        Hallazgo.objects.bulk_create(Hallazgo(periodo=activo, tipo=h.tipo, documento=h.documento, fecha=h.fecha,
                                              detalle=h.detalle) for h in base_mes.hallazgos)
    return Response({"personas": len(base_mes.personas), "atenciones": sum(len(p.atenciones) for p in base_mes.personas),
                     "hallazgos": len(base_mes.hallazgos), "problemas_rips": rips.problemas,
                     "historias_excluidas": len(historias.excluidas)})


@api_view(["GET"])
def base(request):
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    atenciones = activo.atenciones.order_by("documento", "id")
    if grupo := request.query_params.get("grupo"):
        atenciones = atenciones.filter(datos__grupo_eps=grupo)
    if tipo := request.query_params.get("hallazgo"):
        atenciones = atenciones.filter(documento__in=activo.hallazgos.filter(tipo=tipo).values("documento"))
    return Response([a.datos for a in atenciones])


@api_view(["GET"])
def hallazgos(request):
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    return Response([{"tipo": h.tipo, "documento": h.documento, "fecha": h.fecha, "detalle": h.detalle}
                     for h in activo.hallazgos.order_by("tipo", "documento", "fecha")])


# --- Tarea 11 (parte): logs de Fénix y SIGIRES ---

@api_view(["POST"])
@parser_classes([MultiPartParser])
def logs(request):
    """Lee el log que devolvió la plataforma, explica cada error con la regla del programa y guarda como candidatas las
    que ninguna regla explica. Volver a subir el log del mismo radicado reemplaza sus candidatas."""
    archivo = request.FILES.get("archivo")
    if archivo is None:
        return Response({"detail": "Escoja el archivo del log que descargó de Fénix o SIGIRES."}, status=400)
    try:
        log = leer_log(io.BytesIO(archivo.read()))
    except Exception:  # cualquier archivo que no sea un log de plataforma
        return Response({"detail": "No se pudo leer el log. Descárguelo de nuevo de la plataforma, sin abrirlo ni "
                                   "guardarlo con otro programa."}, status=400)
    # shortcut: SIGIRES aún sin reglas cargables (D-07): todos sus errores quedan como candidatos; agregar sus reglas
    # cuando exista el TXT de SIGIRES.
    reglas = cargar_reglas(Path(settings.RECURSOS) / "reglas/202.yaml") if log.plataforma == "FENIX" else []
    explicaciones = explicar(log.errores, reglas)
    with transaction.atomic():
        ReglaCandidata.objects.filter(plataforma=log.plataforma, radicado=log.radicado).delete()
        ReglaCandidata.objects.bulk_create(
            ReglaCandidata(plataforma=log.plataforma, radicado=log.radicado, registro=e.error.registro,
                           campo=e.error.campo, tipo=e.error.tipo, mensaje=e.error.mensaje[:500])
            for e in explicaciones if e.regla is None)
    return Response({"plataforma": log.plataforma, "radicado": log.radicado, "estado": log.estado,
                     "explicaciones": [{"registro": e.error.registro, "campo": e.error.campo, "tipo": e.error.tipo,
                                        "mensaje": e.mensaje, "correccion": e.correccion,
                                        "regla": e.regla.codigo if e.regla else None} for e in explicaciones]})
