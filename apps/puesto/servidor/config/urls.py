from django.conf import settings
from django.urls import path, re_path
from django.views.static import serve

from api import views


def pantallas(request, ruta=""):
    # Cualquier ruta que no sea un archivo devuelve index.html para que Angular la maneje.
    archivo = ruta if ruta and (settings.PANTALLAS_DIR / ruta).is_file() else "index.html"
    # shortcut: serve() de Django no está pensado para servidores públicos; aquí solo atiende al mismo equipo.
    return serve(request, archivo, document_root=settings.PANTALLAS_DIR)


urlpatterns = [
    path("api/estado", views.estado),
    path("api/llave", views.llave),
    path("api/llave/crear", views.llave_crear),
    path("api/llave/abrir", views.llave_abrir),
    path("api/llave/cambiar", views.llave_cambiar),
    path("api/perfil", views.perfil),
    path("api/prueba-excel", views.prueba_excel),
    path("api/periodos", views.periodos),
    path("api/periodo", views.periodo),
    path("api/cargas", views.cargas),
    path("api/procesar", views.procesar),
    path("api/base", views.base),
    path("api/hallazgos", views.hallazgos),
    path("api/logs", views.logs),
    re_path(r"^(?P<ruta>.*)$", pantallas),
]
