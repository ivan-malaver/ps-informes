from django.db import models


class PerfilPuesto(models.Model):
    """Datos del puesto que se llenan una vez y van en encabezados y firmas de los formatos. Hay un solo registro."""

    nombre_puesto = models.CharField(max_length=200, blank=True)
    codigo_habilitacion = models.CharField(max_length=20, blank=True)
    municipio = models.CharField(max_length=100, blank=True)
    institucion = models.CharField(max_length=200, blank=True)
    responsable = models.CharField(max_length=200, blank=True)
    cargo_responsable = models.CharField(max_length=100, blank=True)
    jefe = models.CharField(max_length=200, blank=True)
    cargo_jefe = models.CharField(max_length=100, blank=True)
    actualizado = models.DateTimeField(auto_now=True)

    @classmethod
    def unico(cls):
        return cls.objects.get_or_create(pk=1)[0]
