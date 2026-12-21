# Prueba técnica · Analista de Datos (Power BI + IA)

**Candidato:** Jeremy Martinez · **Entregado:** 21/12/2026 · **Fecha de corte de los datos:** 15/12/2025 (ficticios)

Modelo semántico y dashboard en Power BI para analizar ventas, rentabilidad y cumplimiento de metas de una empresa que vende televisores a clientes corporativos, construido con IA conectada al modelo mediante MCP.

## Entregables
| # | Entregable | Ubicación |
|---|---|---|
| 1 | Proyecto Power BI (PBIP: modelo en TMDL y reporte de 6 páginas) | [`powerbi/PruebaCSC.pbip`](powerbi/) |
| 2 | Archivo de la prueba con **Respuestas**, **Bitacora_IA** (20 registros) y **Analisis_Propuestos** | [`datos/`](datos/) |
| 3 | Documento técnico: modelo, limpieza, medidas, método PVM e IA | [`docs/Documento_tecnico_Jeremy_Martinez.pdf`](docs/Documento_tecnico_Jeremy_Martinez.pdf) |
| 4 | Presentación ejecutiva (12 diapositivas) y copia en PDF | [`presentacion/`](presentacion/) |
| 5 | Validación independiente de las 13 cifras de control (Python) | [`validacion/validacion_independiente.py`](validacion/validacion_independiente.py) |
| 6 | Evidencia del dashboard y de la IA conectada por MCP | [`evidencia/`](evidencia/) |

Material de apoyo: código Power Query y DAX comentado ([`docs/01_PowerQuery_M.md`](docs/01_PowerQuery_M.md), [`docs/02_Modelo_y_DAX.md`](docs/02_Modelo_y_DAX.md)), consultas de criterio al negocio ([`docs/03_Consultas_al_negocio.md`](docs/03_Consultas_al_negocio.md)) y el script que generó la disposición de las páginas ([`scripts_generacion/`](scripts_generacion/)).

## Resultados principales (2025 YTD)
| Indicador | Valor |
|---|---|
| Venta neta | USD 6,396,223.77 (+0.07% vs 2024 comparable) |
| Cumplimiento de meta global | 91.98% |
| Margen bruto | 20.12% (Mainstream −5.34 p.p. de S1 a S2) |
| Proyección de diciembre | USD 932,150.51 (95.85% de la meta) |
| Precio / volumen / mezcla | +243,041 / −99,512 / −139,139 |

## Abrir el proyecto
1. Abrir `powerbi/PruebaCSC.pbip` con Power BI Desktop.
2. **Home > Transform data > Edit parameters**: ajustar `RutaArchivo` a la ruta local del Excel de `datos/`.
3. **Home > Refresh**.

## Calidad de datos (total de control)
3,381 filas recibidas · 18 descartadas (13 duplicados, 3 a precio 0, 2 cantidades atípicas en consulta al negocio) · 3,363 válidas.
USD 14,110,108.66 recibido − 808,579.68 descartado = 13,301,528.98 cargado (diferencia 0).

## Validación independiente
```bash
pip install pandas openpyxl
python validacion/validacion_independiente.py datos/prueba_analista_datos_powerbi_IA_v2_Jeremy_Martinez.xlsx
```

## IA conectada
Claude conectado a Power BI Desktop con el **Power BI Authoring MCP Server** (Microsoft) creó consultas, tablas, relaciones, 64 medidas documentadas, roles RLS y la documentación del modelo. Cada cifra se validó contra el script independiente; los errores detectados y su corrección están en la hoja **Bitacora_IA**.

![Consulta del modelo por MCP](evidencia/10_ia_mcp_resultado.png)

## Dashboard
| | |
|---|---|
| ![Resumen](evidencia/01_resumen_ejecutivo.png) | ![Metas](evidencia/02_metas_vendedores.png) |
| ![Producto](evidencia/03_producto_margen.png) | ![Clientes](evidencia/04_clientes.png) |
| ![Variación](evidencia/05_variacion_2025_vs_2024.png) | ![Calidad](evidencia/06_calidad_datos.png) |

![Modelo](evidencia/07_modelo.png)
