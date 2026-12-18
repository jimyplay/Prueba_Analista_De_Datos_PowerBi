# Prueba técnica · Analista de Datos (Power BI + IA)

Modelo semántico y dashboard en Power BI para analizar ventas, rentabilidad y cumplimiento de metas de una empresa que vende televisores a clientes corporativos. Fecha de corte: 15/12/2025. Todos los datos son ficticios.

## Estructura
| Carpeta | Contenido |
|---|---|
| `datos/` | Archivo de la prueba con las hojas Respuestas, Bitacora_IA y Analisis_Propuestos |
| `validacion/` | `validacion_independiente.py`: limpieza y cifras de control calculadas fuera de Power BI |
| `docs/01_PowerQuery_M.md` | Consultas M de limpieza y transformación |
| `docs/02_Modelo_y_DAX.md` | Modelo estrella, medidas DAX, RLS, selector de métrica y preparación para IA |
| `docs/03_Consultas_al_negocio.md` | Consultas de criterio enviadas al área comercial |
| `powerbi/` | Proyecto Power BI en formato PBIP |

## Validación independiente
```bash
pip install pandas openpyxl
python validacion/validacion_independiente.py datos/prueba_analista_datos_powerbi_IA_v2_Jeremy_Martinez.xlsx
```

## Calidad de datos (total de control)
3,381 filas recibidas · 18 descartadas (13 duplicados, 3 a precio 0, 2 cantidades atípicas) · 3,363 válidas
USD 14,110,108.66 recibido − 808,579.68 descartado = 13,301,528.98 cargado.

## Autor
Jeremy Martinez
