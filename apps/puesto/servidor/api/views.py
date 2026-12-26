import io
import os
import re
import zipfile
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import django
from django.conf import settings
from django.db import transaction
from django.http import FileResponse
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

import nucleo
from basecifrada import desbloqueada, llave_activa
from nucleo.cifrado import LlaveIncorrecta, abrir_llavero, cambiar_contrasena, crear_llavero
from nucleo.base_mes import armar_base
from nucleo.excel import escribir_celdas
from nucleo.formatos.f202 import cargar_receta, encabezado_202, filas_202, generar_202
from nucleo.historias import leer_historias
from nucleo.logs import explicar, leer_log
from nucleo.perfil import cargar_perfil
from nucleo.planos import guardar_zip_fenix, leer_202_diligenciado, txt_fenix, validar_fenix
from nucleo.reglas import cargar_reglas
from nucleo.rips import leer_rips
from nucleo.verificacion import ErrorDeIntegridad

from .archivos import guardar_original, huella, leer_original
from .base_local import abrir_base, esperar_tras_fallo, llave_desarrollo
from .models import Ajuste, Atencion, Carga, Generado, Hallazgo, Pendiente, PerfilPuesto, Periodo, ReglaCandidata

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
    return {"anio": periodo.anio, "mes": periodo.mes, "estado": periodo.estado, "fecha_corte": periodo.fecha_corte}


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
    """rips, historias, plantilla_202 o None (no reconocido), por el nombre y, en un zip, por lo que trae."""
    if nombre.lower().endswith(".xlsx") and "202" in nombre:
        return "plantilla_202"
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
            if tipo == "plantilla_202":
                try:
                    ruta = _guardar_plantilla_202(contenido)
                except ValueError as e:
                    resultado.append({"nombre": nombre, "reconocido": False, "detalle": str(e)})
                    continue
            else:
                ruta = guardar_original(contenido, activo.anio, activo.mes, nombre)
            Carga.objects.create(periodo=activo, tipo=tipo, nombre=nombre, huella=huella(contenido), ruta=str(ruta))
            resultado.append({"nombre": nombre, "reconocido": True, "tipo": tipo, "ya_cargado": False})
        return Response({"archivos": resultado}, status=201)
    return Response([{"nombre": c.nombre, "tipo": c.tipo, "fecha": timezone.localtime(c.fecha).strftime("%Y-%m-%d %H:%M")}
                     for c in activo.cargas.order_by("fecha", "id")])


def _perfil_del_puesto() -> dict:
    perfiles = sorted((Path(settings.DATOS_DIR) / "config" / "puestos").glob("*.yaml"))
    if len(perfiles) != 1:
        raise ValueError("Falta el perfil del puesto en la carpeta de datos (config/puestos)." if not perfiles else
                         "Hay más de un perfil de puesto en la carpeta de datos (config/puestos): deje solo uno.")
    return cargar_perfil(perfiles[0])


def _base_del_mes(activo: Periodo, perfil: dict):
    """Vuelve a leer los originales del mes, descifrados solo en memoria, y arma la base. La usan procesar y el 202, que
    necesita las historias completas (la tabla Atencion guarda solo lo que se muestra, sin texto clínico)."""
    originales = {"rips": {}, "historias": {}}
    for carga in activo.cargas.filter(tipo__in=originales):
        originales[carga.tipo][carga.nombre] = leer_original(Path(carga.ruta))
    if not originales["rips"]:
        raise ValueError("Faltan los RIPS del mes. Pídalos a facturación y cárguelos.")
    rips = leer_rips(originales["rips"])
    historias = leer_historias(originales["historias"], activo.anio, activo.mes)
    return armar_base(rips, historias, activo.anio, activo.mes, perfil), rips, historias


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
    try:
        base_mes, rips, historias = _base_del_mes(activo, perfil)
    except ValueError as e:
        return Response({"detail": str(e)}, status=409)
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


# --- Tarea 11: plantilla del 202, pendientes, 202 por EPS y planos de Fénix ---

MESES = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE",
         "DICIEMBRE"]


# Plantilla oficial del 202: se sube en «Cargar» cuando cambia y queda en la carpeta de datos, en blanco y sin cifrar
# (no trae datos de pacientes). Si trae filas diligenciadas se rechaza, para no dejar datos personales sin cifrar.
def _ruta_plantilla_202() -> Path:
    return Path(settings.DATOS_DIR) / "plantillas" / "202 VINCULADO.xlsx"


def _guardar_plantilla_202(contenido: bytes) -> Path:
    import openpyxl

    try:
        libro = openpyxl.load_workbook(io.BytesIO(contenido), read_only=True)
        filas = list(libro.worksheets[0].iter_rows(values_only=True))
        libro.close()
        inicio, _ = encabezado_202(filas)
    except Exception:  # no es un libro de Excel o no tiene el encabezado del 202
        raise ValueError("No es la plantilla del 202: no se encontró el encabezado con los campos 0 a 118.") from None
    if any(any(v not in (None, "") for v in fila) for fila in filas[inicio + 1:]):
        raise ValueError("La plantilla del 202 trae filas diligenciadas: suba la plantilla en blanco.")
    ruta = _ruta_plantilla_202()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(contenido)
    return ruta


# Salidas del mes (202 y zips): en claro porque Excel y las plataformas las abren; se reemplazan al volver a generar.
def _carpeta_salidas(activo: Periodo, formato: str) -> Path:
    return Path(settings.DATOS_DIR) / "salidas" / f"{activo.anio:04d}" / f"{activo.mes:02d}" / formato


# Pendientes: lista para la pantalla (bloqueantes primero) y respuesta de una persona del puesto. Cada respuesta queda
# en el libro de ajustes y entra al formato como dato del usuario la próxima vez que se genere.
def _campos_que_pide(p: Pendiente) -> dict[int, str]:
    """Campo del formato -> lo que se pide ("fecha" o "valor"). Una pregunta de un grupo de la receta con fecha y valor
    (peso, talla, laboratorios) pide los dos; las demás, solo el valor de su campo."""
    grupo = next((g for g in cargar_receta().grupos if g["nombre"] == p.dato and "pendiente" in g), None) \
        if p.formato == "202" else None
    pide = {int(c): clave for c, clave in (grupo or {}).get("dato", {}).items() if c != "fuente"}
    return pide if p.campo in pide else {p.campo: "valor"}


def _pendiente_json(p: Pendiente, nombres: dict) -> dict:
    complementos = {c.campo: c.respuesta for c in p.complementos.all()}
    return {"id": p.id, "documento": p.documento, "nombre": nombres.get(p.documento, ""), "grupo": p.grupo,
            "dato": p.dato, "formato": p.formato, "campo": p.campo, "fuente_revisada": p.fuente_revisada,
            "pregunta": p.pregunta, "responsable": p.responsable, "bloqueante": p.bloqueante,
            "pide": sorted(set(_campos_que_pide(p).values())),  # ["valor"] o ["fecha", "valor"]
            "respuesta": p.respuesta,
            "respuestas": {clave: complementos.get(campo, p.respuesta if campo == p.campo else None)
                           for campo, clave in _campos_que_pide(p).items()} if p.respuesta else None,
            "respondido_por": p.respondido_por,
            "respondido_en": timezone.localtime(p.respondido_en).strftime("%Y-%m-%d %H:%M") if p.respondido_en else None}


def _nombres(activo: Periodo) -> dict:
    return {a.documento: " ".join(filter(None, [a.datos.get(k) for k in ("nombre1", "nombre2", "apellido1", "apellido2")]))
            for a in activo.atenciones.all()}


@api_view(["GET"])
def pendientes(request):
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    lista = activo.pendientes.filter(complemento_de=None).order_by("-bloqueante", "responsable", "documento", "campo")
    if responsable := request.query_params.get("responsable"):
        lista = lista.filter(responsable=responsable)
    nombres = _nombres(activo)
    return Response([_pendiente_json(p, nombres) for p in lista])


@api_view(["POST"])
def responder_pendiente(request, id):
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    pendiente = activo.pendientes.filter(id=id, complemento_de=None).first()
    if pendiente is None:
        return Response({"detail": "Esa pregunta ya no existe: vuelva a abrir Pendientes."}, status=404)
    pide = _campos_que_pide(pendiente)
    valores = {campo: str(request.data.get(clave, "")).strip() for campo, clave in pide.items()}
    # Cada valor va tal cual a una celda del 202 y a una línea del TXT de Fénix: sin "|" ni saltos que rompan la línea.
    if any(not v or len(v) > 100 or any(c in v for c in "|\r\n") for v in valores.values()):
        que = " y ".join(sorted(set(pide.values())))
        return Response({"detail": f"Escriba {que} (hasta 100 caracteres, sin el carácter |)."}, status=400)
    if "fecha" in pide.values():
        try:
            date.fromisoformat(next(v for c, v in valores.items() if pide[c] == "fecha"))
        except ValueError:
            return Response({"detail": "La fecha debe ser AAAA-MM-DD, por ejemplo 2026-10-15."}, status=400)
    quien = str(request.data.get("quien") or "Usuario del puesto")[:100]
    ahora = timezone.now()
    with transaction.atomic():
        anteriores = {c.campo: c for c in pendiente.complementos.all()}
        for campo, nuevo in valores.items():
            if campo == pendiente.campo:
                anterior = pendiente.respuesta or pendiente.anterior
                pendiente.respuesta, pendiente.respondido_por, pendiente.respondido_en = nuevo, quien, ahora
                pendiente.save()
            else:  # el segundo dato de la pregunta, en su propia fila para que entre a su campo
                complemento = anteriores.get(campo) or Pendiente(
                    periodo=activo, documento=pendiente.documento, grupo=pendiente.grupo, dato=pendiente.dato,
                    formato=pendiente.formato, campo=campo, fuente_revisada=pendiente.fuente_revisada,
                    pregunta=pendiente.pregunta, responsable=pendiente.responsable, complemento_de=pendiente)
                anterior = complemento.respuesta or ""
                complemento.respuesta, complemento.respondido_por, complemento.respondido_en = nuevo, quien, ahora
                complemento.save()
            Ajuste.objects.create(periodo=activo, documento=pendiente.documento, campo=campo, anterior=anterior,
                                  nuevo=nuevo, usuario=quien, motivo=f"Respuesta a: {pendiente.pregunta}"[:300])
    return Response(_pendiente_json(pendiente, _nombres(activo)))


# 202 por EPS: vuelve a armar las filas con las respuestas ya dadas, guarda los pendientes nuevos, llena la plantilla
# oficial (un archivo por grupo, el consolidado y el de revisión) y deja una tarjeta por grupo con su estado:
# «bloqueado» si alguna fila tiene un resultado crítico (P-11), «con_errores» si alguna regla marca error, «listo» si no.
def _resumen_resultados(filas) -> list[dict]:
    """Cuántas filas tienen cada resultado de regla, sin datos de la persona."""
    conteo = Counter((r.codigo, r.severidad, r.mensaje) for f in filas for r in f.resultados)
    return [{"codigo": c, "severidad": s, "mensaje": m, "cantidad": n} for (c, s, m), n in sorted(conteo.items())]


def _estado_grupo(filas, generado: bool) -> str:
    if not filas:
        return "vacio"
    if not generado:
        return "bloqueado"
    return "con_errores" if any(r.severidad == "error" for f in filas for r in f.resultados) else "listo"


@api_view(["GET", "POST"])
def f202(request):
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    if request.method == "POST":
        return _generar_202(request, activo)
    sin_responder = activo.pendientes.filter(formato="202", respuesta__isnull=True)
    respondido = activo.pendientes.filter(formato="202", respondido_en__isnull=False).order_by("-respondido_en").first()
    salida = []
    consolidado_hecho = activo.generados.filter(formato="202", grupo="CONSOLIDADO").exclude(ruta="").exists()
    for g in activo.generados.filter(formato="202").order_by("id"):
        suyos = sin_responder if g.grupo == "CONSOLIDADO" else sin_responder.filter(grupo=g.grupo)
        salida.append({
            "grupo": g.grupo, "estado": g.estado, "filas": g.filas, "pendientes": suyos.count(),
            "preguntas": [{"id": p.id, "documento": p.documento, "pregunta": p.pregunta}
                          for p in suyos.filter(bloqueante=True).order_by("documento", "campo")],
            # RF-21 (suma de los grupos = consolidado) solo se comprueba cuando el consolidado se generó.
            "verificacion": ("Plantilla sin cambios y suma de los grupos igual al consolidado" if consolidado_hecho
                             else "Plantilla sin cambios") if g.ruta else None,
            "resultados": g.resultados, "archivo": Path(g.ruta).name if g.ruta else None,
            # Una respuesta dada después de generar no está en el archivo hasta volver a generar.
            "desactualizado": bool(respondido and respondido.respondido_en > g.fecha)})
    return Response(salida)


def _generar_202(request, activo: Periodo):
    corte = str(request.data.get("fecha_corte") or activo.fecha_corte or date.today().isoformat())
    try:
        date.fromisoformat(corte)
    except ValueError:
        return Response({"detail": "La fecha de corte debe ser AAAA-MM-DD."}, status=400)
    try:
        perfil = _perfil_del_puesto()
        base_mes, _, _ = _base_del_mes(activo, perfil)
    except ValueError as e:
        return Response({"detail": str(e)}, status=409)
    plantilla = _ruta_plantilla_202()
    if not plantilla.exists():
        return Response({"detail": "Falta la plantilla oficial del 202: cárguela en «Cargar» (archivo .xlsx en blanco)."},
                        status=409)
    respondidos = activo.pendientes.filter(formato="202", respuesta__isnull=False)
    filas, nuevos = filas_202(base_mes, corte, perfil, respuestas={(p.documento, p.campo): p.respuesta for p in respondidos})
    for viejo in activo.generados.filter(formato="202"):  # un grupo que ahora queda bloqueado no debe dejar su archivo viejo
        if viejo.ruta:
            Path(viejo.ruta).unlink(missing_ok=True)
    revision = _ruta_revision(activo)
    if revision:
        revision.unlink()
    # shortcut: se genera dentro de la petición (unos 20 s por archivo con Excel); pasar a una tarea en segundo plano si
    # la pantalla se queda esperando demasiado.
    try:
        generados = generar_202(filas, plantilla, _carpeta_salidas(activo, "202"), f"{MESES[activo.mes - 1]}_{activo.anio}",
                                perfil, nuevos)
    except ErrorDeIntegridad as e:
        # El detalle completo puede tener miles de celdas: en pantalla, cuántas y dónde empieza; nunca los valores.
        primera = e.diferencias[0]
        return Response({"detail": f"No se entregó el 202: al llenarlo cambiaron {len(e.diferencias)} elementos de la "
                                   f"plantilla (el primero en {primera['hoja']}, {primera['propiedad']}). Revise que la "
                                   "plantilla cargada sea la oficial, sin cambios, y vuelva a generar."}, status=409)
    except ValueError as e:
        return Response({"detail": f"No se entregó el 202: {e}"}, status=409)
    por_grupo = {g.grupo: g for g in generados}
    grupos = {"CONSOLIDADO": filas, **{g: [f for f in filas if f.grupo_eps == g] for g in perfil["grupos_formatos_por_eps"]}}
    grupo_de = {f.documento: f.grupo_eps for f in filas}
    campos = {f.documento: f.campos for f in filas}
    with transaction.atomic():
        activo.fecha_corte = corte
        activo.save()
        activo.pendientes.filter(formato="202", respuesta__isnull=True).delete()
        Pendiente.objects.bulk_create(
            Pendiente(periodo=activo, documento=p.documento, grupo=grupo_de.get(p.documento, ""), dato=p.dato,
                      formato=p.formato, campo=p.campo, fuente_revisada=p.fuente_revisada, pregunta=p.pregunta,
                      responsable=p.responsable, bloqueante=p.bloqueante,
                      anterior=campos.get(p.documento, {}).get(p.campo, ""))
            for p in nuevos)
        activo.generados.filter(formato="202").delete()
        for grupo, suyas in grupos.items():
            hecho = por_grupo.get(grupo)
            Generado.objects.create(periodo=activo, formato="202", grupo=grupo, filas=len(suyas),
                                    ruta=str(hecho.ruta) if hecho else "", huella=hecho.huella if hecho else "",
                                    estado=_estado_grupo(suyas, hecho is not None), resultados=_resumen_resultados(suyas))
    return Response({"fecha_corte": corte, "filas": len(filas), "pendientes": len(nuevos),
                     "revision": por_grupo["REVISION"].ruta.name if "REVISION" in por_grupo else None}, status=201)


def _ruta_revision(activo: Periodo) -> Path | None:
    return next(_carpeta_salidas(activo, "202").glob("*_REVISION.xlsx"), None)


@api_view(["POST"])
def abrir_202(request, grupo):
    """Abre en el Excel del equipo el 202 ya generado del grupo (o el de revisión)."""
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    if grupo == "REVISION":
        ruta = _ruta_revision(activo)
    else:
        g = activo.generados.filter(formato="202", grupo=grupo).first()
        ruta = Path(g.ruta) if g and g.ruta else None
    if ruta is None or not ruta.exists():
        return Response({"detail": "Ese 202 no está generado. Responda los pendientes que lo bloquean y genere de nuevo."},
                        status=404)
    os.startfile(ruta)  # shortcut: solo Windows, que es donde corre el puesto
    return Response({"abierto": ruta.name})


# Planos de Fénix: se arman leyendo el 202 ya generado del grupo (lo que se entrega por correo y lo que va a Fénix son
# lo mismo), se pasan por las reglas del 202 y, si no hay críticos, se guarda el zip con el nombre oficial.
def _resultados_por_linea(resultados) -> list[dict]:
    return [{"linea": linea, "codigo": r.codigo, "severidad": r.severidad, "mensaje": r.mensaje,
             "campos": list(r.campos), "correccion": r.correccion} for linea, r in resultados]


@api_view(["POST"])
def plano_fenix(request, grupo):
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    g = activo.generados.filter(formato="202", grupo=grupo).first()
    if g is None or not g.ruta or not Path(g.ruta).exists():
        return Response({"detail": "Primero genere el 202 de ese grupo (pantalla 202)."}, status=409)
    try:
        perfil = _perfil_del_puesto()
        filas = leer_202_diligenciado(Path(g.ruta))
        resultados = validar_fenix(filas, activo.fecha_corte)
        if any(r.severidad == "critico" for _, r in resultados):
            return Response({"detail": "El TXT no se generó: hay errores críticos. Corríjalos y genere el 202 de nuevo.",
                             "resultados": _resultados_por_linea(resultados)}, status=409)
        carpeta = _carpeta_salidas(activo, "fenix") / grupo  # el zip de cada grupo lleva el mismo nombre oficial
        plano = guardar_zip_fenix(txt_fenix(filas), carpeta, date.fromisoformat(activo.fecha_corte), perfil)
    except ValueError as e:
        return Response({"detail": str(e)}, status=409)
    with transaction.atomic():
        activo.generados.filter(formato="fenix", grupo=grupo).delete()
        hecho = Generado.objects.create(periodo=activo, formato="fenix", grupo=grupo, ruta=str(plano.ruta),
                                        filas=len(filas), huella=plano.huella, tamano=plano.tamano, estado="listo",
                                        resultados=_resultados_por_linea(resultados))
    return Response(_plano_json(hecho), status=201)


def _plano_json(g: Generado) -> dict:
    return {"id": g.id, "plataforma": g.formato, "grupo": g.grupo, "nombre": Path(g.ruta).name, "tamano": g.tamano,
            "huella": g.huella, "lineas": g.filas, "resultados": g.resultados}


@api_view(["GET"])
def planos(request):
    activo = Periodo.activo()
    if activo is None:
        return _sin_periodo()
    return Response([_plano_json(g) for g in activo.generados.filter(formato="fenix").order_by("grupo")])


@api_view(["POST"])
def plano_sigires(request, eps):
    # shortcut: SIGIRES sin hacer hasta tener su anexo técnico (D-07); se responde claro en lugar de adivinar campos.
    return Response({"detail": "El TXT de SIGIRES todavía no está disponible: falta el anexo técnico de la plataforma."},
                    status=501)


@api_view(["GET"])
def archivo_plano(request, id):
    activo = Periodo.activo()
    g = activo.generados.filter(formato="fenix", id=id).first() if activo else None
    if g is None or not Path(g.ruta).exists():
        return Response({"detail": "Ese archivo ya no existe: genérelo de nuevo."}, status=404)
    return FileResponse(open(g.ruta, "rb"), as_attachment=True, filename=Path(g.ruta).name)
