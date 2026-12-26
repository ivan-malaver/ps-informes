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


class Periodo(models.Model):
    """Mes de trabajo. El activo es el último que se escogió."""

    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField()
    estado = models.CharField(max_length=20, default="abierto")
    escogido = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["anio", "mes"], name="un_periodo_por_mes")]

    @classmethod
    def activo(cls):
        return cls.objects.order_by("-escogido", "-id").first()


class Carga(models.Model):
    """Archivo original cargado: se guarda cifrado en disco (api/archivos.py); aquí solo su huella y dónde está."""

    periodo = models.ForeignKey(Periodo, on_delete=models.CASCADE, related_name="cargas")
    tipo = models.CharField(max_length=20)  # rips, historias
    nombre = models.CharField(max_length=255)
    huella = models.CharField(max_length=64)
    ruta = models.CharField(max_length=500)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["periodo", "huella"], name="un_original_por_periodo")]


class Atencion(models.Model):
    """Una consulta de la base del mes con los datos de la persona, sin texto clínico."""

    periodo = models.ForeignKey(Periodo, on_delete=models.CASCADE, related_name="atenciones")
    documento = models.CharField(max_length=20)
    datos = models.JSONField()


class Hallazgo(models.Model):
    periodo = models.ForeignKey(Periodo, on_delete=models.CASCADE, related_name="hallazgos")
    tipo = models.CharField(max_length=40)
    documento = models.CharField(max_length=20)
    fecha = models.CharField(max_length=10)
    detalle = models.CharField(max_length=300)


class ReglaCandidata(models.Model):
    """Error de un log de plataforma que ninguna regla del programa explica: el administrador decide si se agrega."""

    plataforma = models.CharField(max_length=20)
    radicado = models.CharField(max_length=40)
    registro = models.PositiveIntegerField()
    campo = models.PositiveSmallIntegerField(null=True)
    tipo = models.CharField(max_length=4)
    mensaje = models.CharField(max_length=500)
    fecha = models.DateTimeField(auto_now_add=True)
