# Prueba técnica · Analista de Datos (Power BI + IA)

Modelo semántico y dashboard en Power BI para analizar ventas, rentabilidad y cumplimiento de metas de una empresa que vende televisores a clientes corporativos. Fecha de corte: 15/12/2025. Todos los datos son ficticios.

## Estructura
| Carpeta | Contenido |
|---|---|
| `powerbi/` | Proyecto **PBIP** (`PruebaCSC.pbip`): modelo en TMDL y reporte de 6 páginas en PBIR |
| `datos/` | Archivo de la prueba con las hojas **Respuestas**, **Bitacora_IA** y **Analisis_Propuestos** completas |
| `validacion/` | `validacion_independiente.py`: limpieza y las 13 cifras de control calculadas fuera de Power BI |
| `docs/` | Documento técnico (DOCX y PDF), consultas M, modelo y DAX, consultas al negocio |
| `presentacion/` | Presentación de 12 diapositivas (PPTX con transición Transformación) y su copia en PDF |
| `evidencia/` | Capturas de las 6 páginas del dashboard y del modelo |
| `scripts_generacion/` | Script que generó las páginas del reporte (retícula de 12 columnas) |

## Abrir el proyecto
1. Abrir `powerbi/PruebaCSC.pbip` con Power BI Desktop.
2. En **Home > Transform data > Edit parameters**, ajustar `RutaArchivo` a la ruta local del Excel de la prueba.
3. **Home > Refresh**.

## Validación independiente
```bash
pip install pandas openpyxl
python validacion/validacion_independiente.py datos/prueba_analista_datos_powerbi_IA_v2_Jeremy_Martinez.xlsx
```

## Calidad de datos (total de control)
3,381 filas recibidas · 18 descartadas (13 duplicados, 3 a precio 0, 2 cantidades atípicas) · 3,363 válidas.
USD 14,110,108.66 recibido − 808,579.68 descartado = 13,301,528.98 cargado (diferencia 0).

## IA conectada
Claude con el Power BI Authoring MCP Server (Microsoft) construyó consultas, tablas, relaciones, 64 medidas, roles RLS y documentación. Cada cifra se validó contra el script independiente; los errores detectados están en la hoja Bitacora_IA.

## Autor
Jeremy Martinez

## Capturas
| | |
|---|---|
| ![Resumen](evidencia/01_resumen_ejecutivo.png) | ![Metas](evidencia/02_metas_vendedores.png) |
| ![Producto](evidencia/03_producto_margen.png) | ![Clientes](evidencia/04_clientes.png) |
| ![Variación](evidencia/05_variacion_2025_vs_2024.png) | ![Calidad](evidencia/06_calidad_datos.png) |
