"""Motor de reglas y reglas del 202 (requerimientos v2.0, sección 5). Campos numerados como el anexo técnico: 0 a 118.
Las filas son sintéticas; la extracción del prevalidador usa el archivo real de PS_PUESTO."""

import zipfile
from pathlib import Path

import pytest
import yaml

from nucleo.reglas import (cargar_listas, cargar_reglas, evaluar, evaluar_archivo, evaluar_unico,
                           extraer_listas_prevalidador)

RAIZ = Path(__file__).resolve().parents[1]
REGLAS = cargar_reglas(RAIZ / "reglas/202.yaml")
LISTAS = cargar_listas(RAIZ / "reglas/listas_prevalidador.yaml")
CORTE = "2026-12-10"  # fecha del nombre del archivo 254830299025_10122026


def _fila(nacimiento="1980-01-01", **cambios) -> dict[int, str]:
    """Fila coherente: comodines de "no aplica" en todo, más un dato real (peso y talla con su fecha)."""
    fila = {c: ("1845-01-01" if LISTAS.get(c, {}).get("tipo") == "Fecha" else "0") for c in range(119)}
    fila.update({0: "2", 1: "1", 2: "254830299025", 3: "CC", 4: "1000000001", 5: "PRUEBA", 6: "UNO", 7: "ANA",
                 8: "NONE", 9: nacimiento, 10: "F", 11: "6", 12: "9999", 13: "13", 14: "2", 49: "1800-01-01",
                 29: "2026-11-03", 30: "80.2", 31: "2026-11-03", 32: "170",
                 # campos cuya lista del prevalidador no tiene "0"
                 18: "21", 20: "21", 21: "21", 25: "21", 34: "999", 68: "1845-01-01", 108: "1845-01-01", 113: "21"})
    fila.update({int(k[1:]): v for k, v in cambios.items()})
    return fila


def _codigos(fila) -> list[str]:
    return sorted(r.codigo for r in evaluar(REGLAS, fila, CORTE, LISTAS))


def test_fila_coherente_sin_resultados():
    assert _codigos(_fila()) == []


def test_cop_pareja():
    assert _codigos(_fila(c76="1800-01-01", c102="21")) == []
    assert _codigos(_fila(c76="1800-01-01", c102="0")) == ["R202-COP-1800"]
    assert _codigos(_fila(c76="1845-01-01", c102="21")) == ["R202-COP-1845"]
    assert _codigos(_fila(c76="2026-10-20", c102="123456789012")) == []
    assert _codigos(_fila(c76="2026-10-20", c102="21")) == ["R202-COP-REAL"]


BEBE = {f"c{c}": "21" for c in (43, 44, 45, 46)}  # escala de desarrollo sin resultado, como exige R202-NINOS-0-7


def test_cop_menor_6_meses():
    assert _codigos(_fila(nacimiento="2026-08-10", c76="1845-01-01", c102="0", **BEBE)) == []
    assert _codigos(_fila(nacimiento="2026-08-10", c76="1800-01-01", c102="21", **BEBE)) == ["R202-COP-MENOR-6M"]


@pytest.mark.parametrize("fecha, resultado", [(105, 57), (72, 92), (111, 95), (118, 98), (106, 107)])
def test_laboratorios(fecha, resultado):
    assert _codigos(_fila(**{f"c{fecha}": "2026-10-20", f"c{resultado}": "95"})) == []
    assert _codigos(_fila(**{f"c{fecha}": "2026-10-20", f"c{resultado}": "0"})) == [f"R202-LAB-{fecha}-REAL"]
    assert _codigos(_fila(**{f"c{fecha}": "1800-01-01", f"c{resultado}": "998"})) == []
    assert _codigos(_fila(**{f"c{fecha}": "1800-01-01", f"c{resultado}": "0"})) == [f"R202-LAB-{fecha}-1800"]
    assert _codigos(_fila(**{f"c{fecha}": "1845-01-01", f"c{resultado}": "998"})) == [f"R202-LAB-{fecha}-1845"]


def test_hemoglobina():
    assert _codigos(_fila(c103="2026-10-20", c104="13.5")) == []
    assert _codigos(_fila(c103="2026-10-20", c104="25")) == ["R202-HB-RANGO"]
    assert _codigos(_fila(c103="2026-10-20", c104="1.2")) == ["R202-HB-RANGO"]
    assert _codigos(_fila(c103="1845-01-01", c104="13.5")) == ["R202-HB-SIN-FECHA"]


def test_cuello_uterino():
    assert _codigos(_fila(c86="21", c88="21", c89="0", c90="0")) == []
    assert _codigos(_fila(c86="21", c88="0", c89="0", c90="0")) == ["R202-CUELLO-21"]


def test_no_gestante():
    assert _codigos(_fila(c14="2", c49="1845-01-01")) == ["R202-NO-GESTANTE"]


def test_ninos_0_a_7():
    nino = "2019-03-01"  # 7 años al corte
    sin_resultado = {f"c{c}": "21" for c in (43, 44, 45, 46)}
    assert _codigos(_fila(nacimiento=nino, **sin_resultado)) == []
    assert _codigos(_fila(nacimiento=nino, **{**sin_resultado, "c44": "0"})) == ["R202-NINOS-0-7"]


def test_colonoscopia():
    assert _codigos(_fila(nacimiento="1977-01-01", c66="2026-10-20", c36="2")) == ["R202-COLONOSCOPIA-EDAD"]  # 49 años
    assert _codigos(_fila(nacimiento="1976-01-01", c66="2026-10-20", c36="2")) == []                           # 50 años


def test_edad_a_fecha_de_corte():
    # Cumple 50 el 2026-12-01: tiene 49 el día de la atención (2026-11-03) y 50 a la fecha de corte (2026-12-10).
    assert _codigos(_fila(nacimiento="1976-12-01", c66="2026-11-03", c36="2")) == []


def test_tsh_neonatal():
    tres_meses = "2026-09-10"
    assert _codigos(_fila(nacimiento=tres_meses, c84="1845-01-01", c85="0", **BEBE)) == []
    assert _codigos(_fila(nacimiento=tres_meses, c84="1800-01-01", c85="21", **BEBE)) == ["R202-TSH-2-DIAS"]  # radicado 18832, registro 6
    recien = "2026-12-09"  # 1 día al corte
    assert _codigos(_fila(nacimiento=recien, c84="2026-12-09", c85="5", **BEBE)) == []
    assert _codigos(_fila(nacimiento=recien, c84="1800-01-01", c85="0", **BEBE)) == ["R202-TSH-SIN-DATO"]


def test_fila_solo_comodines():
    resultados = evaluar(REGLAS, _fila(c29="1800-01-01", c30="999", c31="1800-01-01", c32="999"), CORTE, LISTAS)
    assert [(r.codigo, r.severidad) for r in resultados] == [("R202-FILA-SIN-DATO-REAL", "critico")]


def test_119_campos():
    fila = _fila()
    del fila[118]
    assert [(r.codigo, r.severidad) for r in evaluar(REGLAS, fila, CORTE, LISTAS)] == [("R202-119-CAMPOS", "critico")]


def test_valor_fuera_de_lista():
    resultados = evaluar(REGLAS, _fila(c11="9"), CORTE, LISTAS)  # pertenencia étnica: lista del 1 al 6
    assert [(r.codigo, r.severidad, r.campos) for r in resultados] == [("R202-LISTA", "critico", (11,))]


def test_mensajes_en_espanol_y_con_correccion():
    for regla in REGLAS:
        assert regla.mensaje and regla.correccion and regla.fuente, regla.codigo


def test_yaml_editable(tmp_path):
    archivo = tmp_path / "nueva.yaml"
    archivo.write_text(yaml.safe_dump({"version": 1, "reglas": [{
        "codigo": "R-PRUEBA", "forma": "pareja", "campos": [10, 14], "si": {10: "M"}, "entonces": {14: ["0"]},
        "severidad": "error", "mensaje": "Un hombre no puede estar gestante", "correccion": "Poner 0 en el campo 14",
        "fuente": "prueba"}]}, allow_unicode=True), encoding="utf-8")
    reglas = cargar_reglas(archivo)
    assert [r.codigo for r in evaluar(reglas, _fila(c10="M", c14="1"), CORTE, LISTAS)] == ["R-PRUEBA"]
    assert evaluar(reglas, _fila(c10="M", c14="0"), CORTE, LISTAS) == []


def test_extraer_listas_prevalidador(puesto):
    listas = extraer_listas_prevalidador(puesto / "FORMATOS/FO-SW-0003_PREVALIDADOR.xlsb")
    assert len(listas) == 119
    assert listas[85] == {"tipo": "Lista", "valores": ["0", "4", "5", "21"]}
    assert listas[84]["tipo"] == "Fecha" and "1800-01-01" in listas[84]["valores"]
    # AJ-08 revisado el 2026-12-25: así vienen en la hoja Datos (v0.18) y así los aceptó Fénix en el radicado 18832.
    assert listas[68] == listas[108] == {"tipo": "Lista", "valores": ["1845-01-01"]}
    assert listas[1] == {"tipo": None, "valores": []}  # consecutivo: lo pone txt_fenix
    assert listas == LISTAS  # el YAML del repositorio está al día con el prevalidador


def test_radicado_18832_aceptado_por_fenix(puesto):
    # Fénix aceptó las 58 filas ("Exitoso", 0 rechazos). La única observación conocida es la TSH del registro 6
    # (niño de 3 meses con 1800-01-01 y 21), que dio la alerta WA y originó la regla de los campos 84 y 85.
    import zipfile
    txt = zipfile.ZipFile(puesto.parent / "FORMATOS/254830299025_10122026.zip").read("254830299025_10122026.txt").decode("cp1252")
    hallados = [(n, r.codigo, r.severidad) for n, linea in enumerate(txt.splitlines(), 1)
                for r in evaluar(REGLAS, dict(enumerate(linea.split("|"))), CORTE, LISTAS)]
    assert len(txt.splitlines()) == 58
    assert hallados == [(6, "R202-TSH-2-DIAS", "error")]


# --- Formas nuevas de la 3.0 (fase 1): obligatorio, unico y archivo; ciclo de vida ---

def _reglas_de(tmp_path, *reglas) -> list:
    base = {"severidad": "error", "mensaje": "m", "correccion": "c", "fuente": "prueba"}
    archivo = tmp_path / "reglas.yaml"
    archivo.write_text(yaml.safe_dump({"reglas": [{**base, **r} for r in reglas]}, allow_unicode=True), encoding="utf-8")
    return cargar_reglas(archivo)


def test_obligatorio_con_condicion_y_valores(tmp_path):
    reglas = _reglas_de(tmp_path,
                        {"codigo": "C17", "forma": "obligatorio", "campos": ["historia.cintura", "historia.muneca"],
                         "si": {"atencion.edad_anios": "rango:18:200"}},
                        {"codigo": "SIG-06", "forma": "obligatorio", "campos": ["persona.nivel_educativo"], "valores": "rango:1:13"})
    adulto = {"atencion.edad_anios": "40", "historia.cintura": "90", "persona.nivel_educativo": "4"}
    assert [(r.codigo, r.campos) for r in evaluar(reglas, adulto, CORTE, {})] == [("C17", ("historia.muneca",))]
    nino = {"atencion.edad_anios": "5", "persona.nivel_educativo": "20"}
    assert [(r.codigo, r.campos) for r in evaluar(reglas, nino, CORTE, {})] == [("SIG-06", ("persona.nivel_educativo",))]


def test_obligatorio_en_el_202(tmp_path):
    reglas = _reglas_de(tmp_path, {"codigo": "FOR-03", "forma": "obligatorio", "campos": [3], "severidad": "critico"})
    assert [r.severidad for r in evaluar(reglas, _fila(c3=""), CORTE, LISTAS)] == ["critico"]
    assert evaluar(reglas, _fila(), CORTE, LISTAS) == []


def test_unico(tmp_path):
    regla, = _reglas_de(tmp_path, {"codigo": "FOR-02", "forma": "unico", "campos": [3, 4]})
    filas = [_fila(), _fila(c4="1000000002"), _fila(), _fila(c3="TI"), _fila(c4="")]
    assert [i for i, _ in evaluar_unico(regla, filas)] == [2]
    assert evaluar(_reglas_de(tmp_path, {"codigo": "FOR-02", "forma": "unico", "campos": [3, 4]}), _fila(), CORTE, LISTAS) == []


def test_ciclo_de_vida(tmp_path):
    reglas = _reglas_de(tmp_path,
                        {"codigo": "NUEVA", "forma": "obligatorio", "campos": [3], "severidad": "critico", "estado": "candidata"},
                        {"codigo": "VIEJA", "forma": "obligatorio", "campos": [3], "estado": "derogada"})
    assert [(r.codigo, r.severidad) for r in reglas] == [("NUEVA", "advertencia")]  # la candidata solo informa
    with pytest.raises(ValueError, match="todavía no sabe"):
        _reglas_de(tmp_path, {"codigo": "X", "forma": "inventada"})


def test_archivo_sigires(tmp_path):
    from nucleo.perfil import cargar_perfil

    perfil = cargar_perfil(RAIZ / "config/puestos/254830299025.ejemplo.yaml")
    reglas = {r.codigo: r for r in cargar_reglas_archivo(RAIZ / "reglas/sigires.yaml", tmp_path)}
    bueno = tmp_path / "GESTANTE_MSPS_254830299025_06122026.txt"
    bueno.write_bytes("1|MUÑOZ|x\r\n2|ANA|y\r\n".encode("cp1252"))
    assert evaluar_archivo(reglas["SIG-01-ARCHIVO"], bueno) == []
    assert evaluar_archivo(reglas["SIG-02-NOMBRE"], bueno, perfil) == []
    malo = tmp_path / "gestantes.txt"
    malo.write_bytes(b"\xef\xbb\xbf1|x\n2 y\r\n\r\n")
    fallas = evaluar_archivo(reglas["SIG-01-ARCHIVO"], malo)[0].mensaje
    assert all(f in fallas for f in ("bom", "fin_linea", "linea_vacia_final", "separador"))
    assert "nombre" in evaluar_archivo(reglas["SIG-02-NOMBRE"], malo, perfil)[0].mensaje
    with zipfile.ZipFile(tmp_path / "GESTANTE_MSPS_254830299025_06122026.zip", "w") as z:
        z.writestr("a.txt", "1|x\r\n")
        z.writestr("b.csv", "1|x\r\n")
    assert "zip_solo_txt" in evaluar_archivo(reglas["SIG-02-NOMBRE"], tmp_path / "GESTANTE_MSPS_254830299025_06122026.zip",
                                             perfil)[0].mensaje


def cargar_reglas_archivo(ruta: Path, carpeta: Path) -> list:
    """Solo las reglas de forma `archivo` de un catálogo que todavía tiene formas sin implementar."""
    contenido = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    copia = carpeta / f"archivo_{ruta.name}"
    copia.write_text(yaml.safe_dump({"reglas": [r for r in contenido["reglas"] if r["forma"] == "archivo"]},
                                    allow_unicode=True), encoding="utf-8")
    return cargar_reglas(copia)
