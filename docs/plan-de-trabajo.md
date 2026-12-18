# Plan de trabajo

> **2026-12-18:** las etapas 1 y 2 de este plan quedan reemplazadas por las fases 1 a 6 de `requerimientos/requerimientos.md` v2.0 (sección 9). Las etapas 0 y 0.1 forman la fase 0 (hecha). El diseño de la fase 1 está en `superpowers/specs/2026-12-18-fase-1-design.md`.

Cada etapa se cierra con: objetivo, funcionalidades, archivos modificados, pruebas ejecutadas, resultados, errores pendientes, criterios de aceptación y commit. Una etapa no se da por terminada solo porque compila: se acepta con sus pruebas y sus registros.

**Sesiones de trabajo acotadas.** La sesión del 2026-12-16 cubrió la propuesta, la etapa 0 y la etapa 0.1 completas, con varias horas de pruebas de Excel (cada suite con las plantillas reales tarda entre 20 y 30 minutos, y la de resistencia 35). Una sesión así es costosa y difícil de revisar. Desde la etapa 1, cada sesión se dedica a **una sola tarea** del plan (por ejemplo, «inventario de los 42 documentos» o «matriz de licencias») y termina con su commit. Las pruebas largas de Excel se lanzan una sola vez, al cerrar la tarea. El costo exacto de cada sesión lo muestra el comando `/cost` de Claude Code.

| Etapa | Estado | Depende de |
| --- | --- | --- |
| 0. Validación operativa | **En validación** en el puesto | — |
| 0.1. Seguridad y fidelidad documental | Por iniciar | Etapa 0 en desarrollo (hecha) |
| 1. Diseño y arquitectura | Por iniciar | Resultados de las etapas 0 y 0.1 |
| 2. Desarrollo funcional | Por iniciar | Documentos de la etapa 1 aprobados |

## Etapa 0 — Validación operativa

- **Objetivo:** confirmar en un equipo real del puesto lo que ya pasó en desarrollo (informe: `docs/etapas/etapa-0.md`).
- **Entregables:**
  - registro de `probar_ejecutable.ps1` desde el equipo del puesto;
  - lista manual de clics completada;
  - `registro.log` si algo falla;
  - decisión sobre OBSERVATORIO_VIH_NARIÑO.xls (hoja protegida sin celdas libres).
- **Criterio de aceptación:** la prueba automática y la manual salen bien en el equipo del puesto. Si algo falla, se corrige, se recompila y se repite.

## Etapa 0.1 — Seguridad y fidelidad documental

- **Objetivo:** cerrar los riesgos de seguridad y de fidelidad que la etapa 0 dejó abiertos, antes de diseñar con datos de pacientes.
- **Entregables:**
  1. **Cifrado de la base local.** SQLCipher y su gestión de la clave, con prueba de que el archivo no se puede leer sin la clave y de que una clave equivocada no lo daña. Hay que decidir de dónde sale la clave (ver «Decisiones»).
  2. **Protección de la información:**
     - `registro.log` sin datos personales (lista de campos que nunca se registran y una prueba que lo verifica);
     - permisos de la carpeta de datos;
     - borrado de temporales;
     - copia de seguridad cifrada y prueba de restauración.
  3. **Fidelidad celda por celda.** En las celdas escritas y sus vecinas se compara fuente, relleno, bordes, alineación, formato de número y protección, antes y después, en .xlsx, .xls, .xlsb y .xlsm. Se prueba con las 36 plantillas reales (incluido el .ods).
  4. **Análisis de cierres de Excel:**
     - revisión del registro de eventos de Windows sobre las caídas del 2026-12-16;
     - prueba de resistencia (cientos de aperturas seguidas y pedidos simultáneos);
     - tasa de fallos medida y conducta ante una caída (reintento, mensaje, ningún archivo a medio escribir).
- **Criterios de aceptación:**
  - base ilegible sin la clave;
  - 0 datos personales en los registros;
  - 0 diferencias de formato no explicadas en las 36 plantillas;
  - prueba de resistencia sin archivos dañados, con la tasa de caídas registrada y manejada.

## Etapa 1 — Diseño y arquitectura

- **Objetivo:** dejar aprobado el diseño antes de construir módulos.
- **Entregables (5 documentos):**
  1. **Inventario de los 42 documentos** (hecho el 2026-12-17: `docs/requerimientos/inventario-formatos.md`; completar con fuente, campos, reglas y responsable de cada uno): nombre, finalidad, periodicidad, fuente, campos, reglas de validación, responsable, plantilla original, prioridad y estado (diseñado, configurado, probado, aprobado).
  2. **Matriz de licencias:** cada dependencia, con sus dependencias internas, su licencia y si es compatible con vender el producto. Especial atención a las librerías PDF.
  3. **Diseño del intercambio seguro:** cifrado híbrido, firma digital (separada del cifrado), gestión y rotación de claves, verificación de paquetes, cuarentena de paquetes alterados o no autorizados, paquete nominal y agregado.
  4. **Modelo de datos:** base local y central, diccionario de datos, deduplicación, versiones y estados de periodo, roles, auditoría y conservación.
  5. **Modelo de licenciamiento:**
     - licencia por puesto y administración por institución;
     - activación, renovación, vencimiento y validación sin internet permanente;
     - actualizaciones firmadas con verificación previa y recuperación ante fallos;
     - compatibilidad de versiones;
     - reemplazo de equipo.
- **Criterio de aceptación:** los cinco documentos aprobados por el administrador.

## Etapa 2 — Desarrollo funcional

- **Objetivo:** construir los módulos aprobados en la etapa 1, empezando por los cinco formatos del piloto.
- **Criterio de aceptación:** se define por módulo en la etapa 1.

## Decisiones pendientes

| Decisión | Etapa | Opciones |
| --- | --- | --- |
| Plantilla OBSERVATORIO_VIH (hoja protegida) | 0 | Contraseña de la plantilla / versión con celdas desbloqueadas / llenado manual |
| Origen de la clave de cifrado de la base local | 0.1 | **Contraseña al abrir:** la base viaja con la USB y abre en cualquier equipo, pero si se olvida la contraseña los datos no se recuperan sin la clave de recuperación. **Clave atada al usuario de Windows (DPAPI):** sin contraseña, pero la base solo abre con ese usuario en ese equipo, lo que rompe el modo portable. |
