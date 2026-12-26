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
    # Fecha de corte del 202 (AAAA-MM-DD): la del nombre del zip de Fénix; con ella se calcula la edad en las reglas.
    fecha_corte = models.CharField(max_length=10, blank=True)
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


class Pendiente(models.Model):
    """Dato que ninguna fuente trae y que alguien del puesto debe responder. Al volver a generar, los no respondidos se
    reemplazan por los nuevos; los respondidos se conservan y su respuesta entra al formato como dato del usuario."""

    periodo = models.ForeignKey(Periodo, on_delete=models.CASCADE, related_name="pendientes")
    documento = models.CharField(max_length=20)
    grupo = models.CharField(max_length=40)  # grupo de EPS de la persona, para contar los pendientes de cada archivo
    dato = models.CharField(max_length=60)
    formato = models.CharField(max_length=20)
    campo = models.PositiveSmallIntegerField()
    fuente_revisada = models.CharField(max_length=100)
    pregunta = models.CharField(max_length=300)
    responsable = models.CharField(max_length=100)
    bloqueante = models.BooleanField(default=False)
    anterior = models.CharField(max_length=100, blank=True)  # lo que el formato llevaba mientras no hubo respuesta
    respuesta = models.CharField(max_length=100, null=True)
    respondido_por = models.CharField(max_length=100, blank=True)
    respondido_en = models.DateTimeField(null=True)
    # Una pregunta que pide dos datos (fecha y valor de un peso o un laboratorio) guarda el segundo en una fila
    # complemento, ya respondida, para que cada valor entre a su campo del formato. Los complementos no se listan.
    complemento_de = models.ForeignKey("self", null=True, on_delete=models.CASCADE, related_name="complementos")


class Generado(models.Model):
    """Archivo que produjo el programa: un 202 por grupo (también el bloqueado, sin ruta) o un zip para una plataforma."""

    periodo = models.ForeignKey(Periodo, on_delete=models.CASCADE, related_name="generados")
    formato = models.CharField(max_length=20)  # 202, fenix
    grupo = models.CharField(max_length=40)
    ruta = models.CharField(max_length=500, blank=True)
    filas = models.PositiveIntegerField(default=0)
    huella = models.CharField(max_length=64, blank=True)
    tamano = models.PositiveIntegerField(default=0)
    estado = models.CharField(max_length=20)  # listo, con_errores, bloqueado
    resultados = models.JSONField(default=list)  # resultados de las reglas, sin datos de la persona
    fecha = models.DateTimeField(auto_now=True)


class Ajuste(models.Model):
    """Libro de ajustes: cada dato que cambió una persona del puesto, con el valor anterior y quién lo cambió."""

    periodo = models.ForeignKey(Periodo, on_delete=models.CASCADE, related_name="ajustes")
    documento = models.CharField(max_length=20)
    campo = models.PositiveSmallIntegerField()
    anterior = models.CharField(max_length=100, blank=True)
    nuevo = models.CharField(max_length=100)
    motivo = models.CharField(max_length=300)
    usuario = models.CharField(max_length=100)
    fecha = models.DateTimeField(auto_now_add=True)
