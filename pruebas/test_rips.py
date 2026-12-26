"""Lector de RIPS (Res. 3374). Los archivos sintéticos usan datos inventados; la prueba real lee octubre de PS_PUESTO."""

import zipfile

from nucleo.rips import CUPS_MEDICINA, leer_rips

AC1 = "F00001,254830299025,CC,1000000001,01/10/2026,,890201,10,15,,,,,,0.00,0.00,0.00"
AC2 = "F00002,254830299025,TI,1000000002,15/10/2026,,890203,10,15,,,,,,0.00,0.00,0.00"
US1 = "CC,1000000001,EPSS41,2,PRUEBA,UNO,ANA,,30,1,F,25,483,U"


def _envio(carpeta, archivos: dict[str, list[str]], ct: dict[str, int] | None = None, final="\r\n"):
    """Escribe un envío: cada archivo con sus líneas (latin-1, CRLF) y el CT con los conteos dados o reales."""
    carpeta.mkdir(exist_ok=True)
    for nombre, lineas in archivos.items():
        (carpeta / f"{nombre}.TXT").write_bytes(("\r\n".join(lineas) + final).encode("latin-1"))
    conteos = ct if ct is not None else {n: len(l) for n, l in archivos.items()}
    lineas_ct = [f"254830299025,03/11/2026,{n},{c}" for n, c in conteos.items()]
    (carpeta / "CT000001.TXT").write_bytes("\r\n".join(lineas_ct).encode("latin-1"))
    return carpeta


def test_lee_envio_completo(tmp_path):
    lectura = leer_rips(_envio(tmp_path / "rips", {"AC000001": [AC1, AC2], "US000001": [US1]}))
    assert len(lectura.ac) == 2 and len(lectura.us) == 1
    assert lectura.problemas == []
    assert lectura.ac[0]["fecha"] == "2026-10-01"
    assert lectura.ac[0]["archivo"] == "AC000001"
    assert lectura.ac[0]["codigo"] == "890201"
    assert lectura.us[0]["entidad"] == "EPSS41"
    assert lectura.envios[0].ct == "CT000001"
    assert lectura.envios[0].fecha_remision == "2026-11-03"
    assert lectura.envios[0].declarados == {"AC000001": 2, "US000001": 1}


def test_falta_archivo_del_ct(tmp_path):
    lectura = leer_rips(_envio(tmp_path / "rips", {"AC000001": [AC1]}, ct={"AC000001": 1, "AP000001": 3}))
    assert lectura.problemas == ["Falta el archivo AP000001 que anuncia CT000001"]


def test_conteo_no_cuadra(tmp_path):
    lectura = leer_rips(_envio(tmp_path / "rips", {"AC000001": [AC1, AC2]}, ct={"AC000001": 3}))
    assert lectura.problemas == ["AC000001 tiene 2 registros y el CT000001 anuncia 3"]


def test_ultima_linea_sin_salto_y_lineas_vacias(tmp_path):
    sin_salto = leer_rips(_envio(tmp_path / "a", {"AC000001": [AC1, AC2]}, final=""))
    vacias = leer_rips(_envio(tmp_path / "b", {"AC000001": [AC1, AC2]}, ct={"AC000001": 2}, final="\r\n\r\n\r\n"))
    assert len(sin_salto.ac) == 2 and sin_salto.problemas == []
    assert len(vacias.ac) == 2 and vacias.problemas == []


def test_lee_latin1(tmp_path):
    us = "CC,1000000001,EPSS41,2,MUÑOZ,PEÑA,ANA,,30,1,F,25,483,U"
    lectura = leer_rips(_envio(tmp_path / "rips", {"US000001": [us]}))
    assert lectura.us[0]["apellido1"] == "MUÑOZ"


def test_zip_igual_que_carpeta(tmp_path):
    carpeta = _envio(tmp_path / "rips", {"AC000001": [AC1, AC2], "US000001": [US1]})
    archivo_zip = tmp_path / "rips.zip"
    with zipfile.ZipFile(archivo_zip, "w") as z:
        for f in carpeta.iterdir():
            z.write(f, f"rips/{f.name}")
    desde_zip, desde_carpeta = leer_rips(archivo_zip), leer_rips(carpeta)
    assert desde_zip.ac == desde_carpeta.ac and desde_zip.us == desde_carpeta.us
    assert desde_zip.problemas == []


def test_repetidos_por_clave_de_negocio(tmp_path):
    lectura = leer_rips(_envio(tmp_path / "rips", {"AC000001": [AC1, AC1, AC2]}))
    assert len(lectura.repetidos) == 1
    assert lectura.repetidos[0]["documento"] == "1000000001"


def test_octubre_real(puesto):
    rips = puesto / "DOCUEMNTACION DILIGENCIADA Y ENVIADA/02. OCTUBRE 2026/10-11-2026/rips"
    lectura = leer_rips(rips)
    assert len(lectura.envios) == 7
    assert len(lectura.ac) == 225
    assert sum(r["codigo"] in CUPS_MEDICINA for r in lectura.ac) == 177
    assert lectura.problemas == []


def test_en_memoria_igual_que_carpeta(tmp_path):
    carpeta = _envio(tmp_path / "rips", {"AC000001": [AC1, AC2], "US000001": [US1]})
    en_memoria = {f.name: f.read_bytes() for f in carpeta.iterdir()}
    assert leer_rips(en_memoria) == leer_rips(carpeta)
    archivo_zip = tmp_path / "rips.zip"
    with zipfile.ZipFile(archivo_zip, "w") as z:
        for f in carpeta.iterdir():
            z.write(f, f.name)
    assert leer_rips({"rips.zip": archivo_zip.read_bytes(), "otro.pdf": b"%PDF"}) == leer_rips(carpeta)
