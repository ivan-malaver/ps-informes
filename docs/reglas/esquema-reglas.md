# Esquema de las reglas (versión 3.0)

Todas las reglas viven en `reglas/*.yaml`. El motor (`nucleo/reglas`) las carga, las valida y las aplica. Este documento es la referencia para escribir una regla nueva; el formulario del administrador (sección 7.5 de los requerimientos) genera exactamente esta estructura.

## Campos de una regla

| Campo | Obligatorio | Descripción |
| --- | --- | --- |
| `codigo` | Sí | Único en todo el catálogo. Prefijos: `R202-`, `IDE-`, `CLA-`, `LAB-`, `FOR-`, `SIG-`, `CAL-`, `PAI-`, `PLN-`, `ENT-`, `DOC-` |
| `forma` | Sí | Una de la tabla de formas |
| `severidad` | Sí | `critico` bloquea la salida; `error` genera con marca; `advertencia` informa |
| `mensaje` | Sí | Español, para la responsable |
| `correccion` | Sí | Qué hacer, en español |
| `fuente` | Sí | Norma, log de plataforma o decisión con fecha |
| `aplica_a` | No | Formatos o salidas (`"202"`, `seguimiento_v2`, `todos`…) |
| `campos` | Según la forma | Nombres del diccionario de datos o números de campo de un plano |
| `si` / `entonces` | Según la forma | Condición y exigencia |
| `responsable` | No | Rol a quien se pregunta: `admisiones`, `medico`, `odontologo`, `vacunadora`, `enfermeria`, `facturacion` |
| `nivel` | No (por defecto `puesto`) | `nacional`, `departamento`, `institucion`, `puesto` |
| `estado` | No (por defecto `vigente`) | `vigente`, `candidata`, `derogada` |
| `vigente_desde` / `vigente_hasta` | No | AAAA-MM-DD |
| `prueba` | Sí para `vigente` | Nombre del caso de prueba |

## Marcas de valor

| Marca | Significado |
| --- | --- |
| `@fecha_real` | Fecha válida que no es comodín (1800-01-01, 1805…1845-01-01) |
| `rango:MIN:MAX` | Número dentro del rango, inclusive |
| `re:EXPRESION` | Expresión regular completa |
| `distinto:VALOR` | Cualquier valor menos ese |
| `vacio` / `no_vacio` | Celda vacía o con valor |
| `@perfil.CLAVE` | Valor del perfil del puesto (`config/puestos/<código>.yaml`) |
| `@catalogo.CLAVE` | Valor de un catálogo (CIE-10, CUPS, municipios, esquema PAI) |

## Formas

| Forma | Claves propias | Ejemplo |
| --- | --- | --- |
| `cantidad_campos` | `cantidad`, `linea` | R202-119-CAMPOS |
| `lista` | `valores`, `prohibidos` | SIG-04-FINALIDAD |
| `fila_con_dato_real` | `desde` | R202-FILA-SIN-DATO-REAL |
| `pareja` | `si`, `entonces` | R202-COP-1800 |
| `edad` | `edad_dias`, `edad_meses`, `edad_anios`, `entonces` | R202-TSH-2-DIAS |
| `rango` | `si`, `entonces` con `rango:` | R202-HB-RANGO |
| `obligatorio` | `si`, `responsable`, `buscar_en` | SIG-06-NIVEL-EDUCATIVO |
| `unico` | `dentro_de`, `conservar` | FOR-02-202-UNA-FILA |
| `clasificacion` | `tabla` o `filas` (en orden, gana la primera), `sino`, `campo_resultado` | CLA-03-PROGRAMA-RIAS |
| `cruce` | `con`, `clave`, `comparar`, `exigir` | IDE-01-CRUCE |
| `suma_partes` | `partes`, `total` | FOR-05-POR-EPS |
| `formula_control` | `igual_a` | FOR-11-BAI-RIPS-PROCESADOS |
| `columna_mes` | — (usa la huella de encabezados) | FOR-12-COLUMNA-MES |
| `archivo` | `exigir` (codificación, BOM, separador, fin de línea, nombre, largo de ruta, vínculos) | SIG-01-ARCHIVO |
| `texto_prohibido` | `buscar`, `donde` | PAI-01-SIN-VIVIENDA |
| `plausibilidad` | `rangos` por dato | LAB-07-PLAUSIBLE |
| `fechas_ordenadas` | `permitir_iguales`, `al_fallar` | LAB-06-FECHAS-ORDENADAS |
| `evidencia` | `si`, `entonces` | PLN-01-EVIDENCIA |
| `alcance` | `si`, `entonces` | DOC-01-ALCANCE-EPS |

## Cómo se agrega una regla

1. Escribirla con el formulario del administrador o en el YAML del dominio.
2. Dejarla como `candidata` y correrla sobre un mes cerrado: el programa muestra cuántos registros cumplen y fallan.
3. Escribir su prueba (`pruebas/`), con un caso que cumple y uno que falla.
4. Pasarla a `vigente`. `pruebas/test_catalogo_reglas.py` impide una regla vigente sin prueba.

## Archivos que no son reglas

- `reglas/indicadores.yaml`: fichas técnicas de los indicadores (M10).
- `reglas/metas_terapeuticas.yaml`: puntaje de metas de la EPS (RF-46).
- `reglas/listas_prevalidador.yaml`: valores permitidos del 202 (se regenera con el extractor).
