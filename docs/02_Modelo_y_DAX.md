# Modelo semántico y medidas DAX – Prueba Analista de Datos CSC

## 1. Modelo (esquema estrella)

```
                dCliente (ClienteID)                dLinea (LineaNegocio)
                      │1                               │1            │1
                      │*                               │*            │*
dFecha (Fecha) 1──* fVentas *──1 dProducto (ProductoID)          fMetas
     │1               │*                                  (LineaNegocioMeta, VendedorID, MesFecha)
     │                └──*──1 dVendedor (VendedorID) 1──────────────*┘
     └───────────────────────────────────────────────────────*┘ (MesFecha)
Tablas sin relación: Calidad_Ventas, CalidadProblemas, Costos (ya aplicado en fVentas), Seguridad, Selector Métrica
```

| Desde (muchos) | Hacia (uno) | Cardinalidad / dirección |
|---|---|---|
| fVentas[Fecha] | dFecha[Fecha] | *:1, simple |
| fVentas[ClienteID] | dCliente[ClienteID] | *:1, simple |
| fVentas[ProductoID] | dProducto[ProductoID] | *:1, simple |
| fVentas[VendedorID] | dVendedor[VendedorID] | *:1, simple |
| dProducto[LineaNegocio] | dLinea[LineaNegocio] | *:1, simple |
| fMetas[MesFecha] | dFecha[Fecha] | *:1, simple (meta al día 1 de cada mes) |
| fMetas[VendedorID] | dVendedor[VendedorID] | *:1, simple (vacío en metas Global / Línea) |
| fMetas[LineaNegocioMeta] | dLinea[LineaNegocio] | *:1, simple (vacío en metas Global / Vendedor) |

Buenas prácticas aplicadas: ocultar columnas llave en hechos, ocultar `dProducto[LineaNegocio]` (usar siempre `dLinea`),
marcar `dFecha` como tabla de fechas (**Table tools > Mark as date table**), medidas en tabla `_Medidas` con carpetas,
formato de moneda/porcentaje en cada medida y descripción en todas.

## 2. Tabla de fechas (Modeling > New table)
```dax
dFecha =
VAR Corte = DATE ( 2025, 12, 15 )
RETURN
    ADDCOLUMNS (
        CALENDAR ( DATE ( 2024, 1, 1 ), DATE ( 2025, 12, 31 ) ),
        "Año", YEAR ( [Date] ),
        "MesNum", MONTH ( [Date] ),
        "Mes", FORMAT ( [Date], "mmm" ),
        "AñoMes", FORMAT ( [Date], "yyyy-mm" ),
        "MesInicio", DATE ( YEAR ( [Date] ), MONTH ( [Date] ), 1 ),
        "Trimestre", "T" & QUARTER ( [Date] ),
        "Semestre", IF ( MONTH ( [Date] ) <= 6, "S1", "S2" ),
        "EnPeriodoComparable", [Date] <= DATE ( YEAR ( [Date] ), MONTH ( Corte ), DAY ( Corte ) ),
        "HastaCorte", [Date] <= Corte
    )
```
Renombrar la columna `Date` a `Fecha` y ordenar `Mes` por `MesNum`.

## 3. Medidas (tabla `_Medidas`)

### 01 Base
```dax
Fecha Corte = DATE ( 2025, 12, 15 )
-- Fecha de corte oficial de la información.

Venta Neta = SUM ( fVentas[VentaNeta] )
-- Venta neta en USD (después de descuento, incluye devoluciones como negativo).

Unidades = SUM ( fVentas[Cantidad] )
-- Unidades netas (ventas menos devoluciones).

Venta Bruta = SUMX ( fVentas, fVentas[Cantidad] * fVentas[PrecioUnitario] )
-- Venta antes de descuento: cantidad x precio unitario.

Devoluciones = - CALCULATE ( [Venta Neta], fVentas[Cantidad] < 0 )
-- Monto devuelto en valor absoluto.

Costo = SUMX ( fVentas, fVentas[Cantidad] * fVentas[CostoUnitario] )
-- Costo de lo vendido con el costo vigente en la fecha de cada venta.

Venta con Costo = CALCULATE ( [Venta Neta], NOT ISBLANK ( fVentas[CostoUnitario] ) )
-- Venta de las líneas que tienen costo (excluye P057).

Margen Bruto = [Venta con Costo] - [Costo]
-- Margen bruto en USD.

Margen Bruto % = DIVIDE ( [Margen Bruto], [Venta con Costo] )
-- Margen bruto sobre la venta con costo.

Venta sin Costo = [Venta Neta] - [Venta con Costo]
-- Control: venta que queda fuera del margen por no tener costo.
```

### 02 Tiempo
```dax
Venta YTD = CALCULATE ( [Venta Neta], DATESYTD ( dFecha[Fecha] ) )

Unidades YTD = CALCULATE ( [Unidades], DATESYTD ( dFecha[Fecha] ) )

Venta MTD = CALCULATE ( [Venta Neta], DATESMTD ( dFecha[Fecha] ) )

Venta Mes Anterior = CALCULATE ( [Venta Neta], PREVIOUSMONTH ( dFecha[Fecha] ) )

Venta AA =
CALCULATE ( [Venta Neta], SAMEPERIODLASTYEAR ( dFecha[Fecha] ), dFecha[EnPeriodoComparable] = TRUE () )
-- Mismo periodo del año anterior, limitado a días equivalentes a la fecha de corte (01/01 al 15/12).

Unidades AA =
CALCULATE ( [Unidades], SAMEPERIODLASTYEAR ( dFecha[Fecha] ), dFecha[EnPeriodoComparable] = TRUE () )

Venta YTD AA =
CALCULATE ( [Venta YTD], SAMEPERIODLASTYEAR ( dFecha[Fecha] ), dFecha[EnPeriodoComparable] = TRUE () )

Var % AA = DIVIDE ( [Venta Neta] - [Venta AA], [Venta AA] )

Var % YTD AA = DIVIDE ( [Venta YTD] - [Venta YTD AA], [Venta YTD AA] )

Promedio Móvil 3M =
CALCULATE (
    AVERAGEX ( VALUES ( dFecha[MesInicio] ), [Venta Neta] ),
    DATESINPERIOD ( dFecha[Fecha], MAX ( dFecha[Fecha] ), -3, MONTH )
)
-- Promedio de la venta mensual de los últimos 3 meses (dic-2025 es parcial al 15/12).
```

### 03 Metas
```dax
Nivel Meta Aplicable =
VAR FiltroVend =
    ISFILTERED ( dVendedor )
        || COUNTROWS ( ALL ( dVendedor ) ) < MAX ( dVendedor[TotalVendedores] )  -- RLS activo
VAR FiltroLinea = ISFILTERED ( dLinea )
RETURN
    SWITCH ( TRUE (),
        FiltroVend && FiltroLinea, "Vendedor + Línea",
        FiltroVend, "Vendedor",
        FiltroLinea, "Línea de negocio",
        "Global" )
-- Elige el nivel de meta según el contexto. Los niveles NO se suman entre sí.
```
Columna calculada de apoyo en dVendedor (se calcula sin RLS): `TotalVendedores = COUNTROWS ( ALL ( dVendedor ) )`

```dax
Meta Prorrateada =
VAR Corte = [Fecha Corte]
RETURN
    SUMX (
        VALUES ( dFecha[MesInicio] ),
        VAR Mes = dFecha[MesInicio]
        VAR DiasMes = DAY ( EOMONTH ( Mes, 0 ) )
        VAR DiasSel = CALCULATE ( COUNTROWS ( dFecha ), KEEPFILTERS ( dFecha[Fecha] <= Corte ) )
        VAR MetaMes = CALCULATE ( SUM ( fMetas[MetaVentas] ), REMOVEFILTERS ( dFecha ), dFecha[Fecha] = Mes )
        RETURN DIVIDE ( MetaMes * DiasSel, DiasMes )
    )
-- Meta mensual x días del mes en contexto hasta la fecha de corte / días del mes (prorratea diciembre 15/31).

Meta =
VAR Nivel = [Nivel Meta Aplicable]
RETURN
    IF ( ISFILTERED ( dProducto ), BLANK (),   -- no hay metas por marca / modelo / producto
        CALCULATE ( [Meta Prorrateada], fMetas[NivelMeta] = Nivel ) )

Meta Global = CALCULATE ( [Meta Prorrateada], fMetas[NivelMeta] = "Global" )

Meta Mes Completo =
VAR Nivel = [Nivel Meta Aplicable]
VAR Mes = DATE ( YEAR ( [Fecha Corte] ), MONTH ( [Fecha Corte] ), 1 )
RETURN CALCULATE ( SUM ( fMetas[MetaVentas] ), fMetas[NivelMeta] = Nivel, REMOVEFILTERS ( dFecha ), dFecha[Fecha] = Mes )
-- Meta completa (sin prorrateo) del mes de la fecha de corte.

Cumplimiento % = DIVIDE ( [Venta Neta], [Meta] )

Cumplimiento YTD % = CALCULATE ( [Cumplimiento %], DATESYTD ( dFecha[Fecha] ) )

Brecha vs Meta = [Venta Neta] - [Meta]

Proyección Cierre Mes =
VAR Corte = [Fecha Corte]
VAR Ini = DATE ( YEAR ( Corte ), MONTH ( Corte ), 1 )
VAR VentaMes = CALCULATE ( [Venta Neta], DATESBETWEEN ( dFecha[Fecha], Ini, Corte ) )
RETURN DIVIDE ( VentaMes, DAY ( Corte ) ) * DAY ( EOMONTH ( Corte, 0 ) )
-- Run-rate lineal por días calendario del mes de la fecha de corte.

Cumplimiento Proyectado % = DIVIDE ( [Proyección Cierre Mes], [Meta Mes Completo] )

Semáforo Color =
VAR c = [Cumplimiento %]
RETURN SWITCH ( TRUE (), ISBLANK ( c ), BLANK (), c >= 1, "#2E7D32", c >= 0.9, "#F9A825", "#C62828" )
-- Verde >= 100%, amarillo 90-99.9%, rojo < 90%. Usar en Format > Conditional formatting > Field value.
```

### 04 Clientes
```dax
Venta Acum % Cliente =
VAR VentaCli = [Venta Neta]
VAR Tabla = ADDCOLUMNS ( ALLSELECTED ( dCliente[ClienteID] ), "@v", [Venta Neta] )
VAR Total = SUMX ( Tabla, [@v] )
VAR Acum = SUMX ( FILTER ( Tabla, [@v] >= VentaCli ), [@v] )
RETURN IF ( NOT ISBLANK ( VentaCli ), DIVIDE ( Acum, Total ) )
-- % acumulado de venta (Pareto). Responde a los filtros de la página.

Clase ABC =
VAR VentaCli = [Venta Neta]
VAR Tabla = ADDCOLUMNS ( ALLSELECTED ( dCliente[ClienteID] ), "@v", [Venta Neta] )
VAR Total = SUMX ( Tabla, [@v] )
VAR AcumPrevio = SUMX ( FILTER ( Tabla, [@v] > VentaCli ), [@v] )
RETURN IF ( ISBLANK ( VentaCli ), BLANK (),
    SWITCH ( TRUE (), AcumPrevio < 0.8 * Total, "A", AcumPrevio < 0.95 * Total, "B", "C" ) )

Clientes 80% =
VAR Tabla = ADDCOLUMNS ( VALUES ( dCliente[ClienteID] ), "@v", [Venta Neta] )
VAR Total = SUMX ( Tabla, [@v] )
RETURN
    COUNTROWS (
        FILTER ( Tabla,
            VAR v = [@v]
            RETURN SUMX ( FILTER ( Tabla, [@v] > v ), [@v] ) < 0.8 * Total && v > 0 ) )
-- Clientes que concentran el 80% de la venta (incluye al que cruza el 80%).

Clientes Activos = CALCULATE ( DISTINCTCOUNT ( fVentas[ClienteID] ), fVentas[Cantidad] > 0 )

Clientes Nuevos =
VAR Ini = MIN ( dFecha[Fecha] )
VAR Periodo = CALCULATETABLE ( VALUES ( fVentas[ClienteID] ), fVentas[Cantidad] > 0 )
VAR Previos = CALCULATETABLE ( VALUES ( fVentas[ClienteID] ), fVentas[Cantidad] > 0, REMOVEFILTERS ( dFecha ), dFecha[Fecha] < Ini )
RETURN COUNTROWS ( EXCEPT ( Periodo, Previos ) )

Clientes Recurrentes =
VAR Ini = MIN ( dFecha[Fecha] )
VAR Periodo = CALCULATETABLE ( VALUES ( fVentas[ClienteID] ), fVentas[Cantidad] > 0 )
VAR Previos = CALCULATETABLE ( VALUES ( fVentas[ClienteID] ), fVentas[Cantidad] > 0, REMOVEFILTERS ( dFecha ), dFecha[Fecha] < Ini )
RETURN COUNTROWS ( INTERSECT ( Periodo, Previos ) )

Clientes Perdidos =
VAR Corte = [Fecha Corte]
VAR Compro2024 = CALCULATETABLE ( VALUES ( fVentas[ClienteID] ), fVentas[Cantidad] > 0, REMOVEFILTERS ( dFecha ), dFecha[Año] = 2024 )
VAR Ult180 = CALCULATETABLE ( VALUES ( fVentas[ClienteID] ), fVentas[Cantidad] > 0, REMOVEFILTERS ( dFecha ),
                 DATESBETWEEN ( dFecha[Fecha], Corte - 179, Corte ) )
RETURN COUNTROWS ( EXCEPT ( Compro2024, Ult180 ) )
-- Compró en 2024 y no tiene compras en los últimos 180 días a la fecha de corte (19/06/2025 - 15/12/2025).

Es Cliente Perdido =
VAR c = SELECTEDVALUE ( dCliente[ClienteID] )
RETURN IF ( NOT ISBLANK ( c ), IF ( [Clientes Perdidos] = 1, "Perdido", "Activo" ) )
-- Para listar los clientes perdidos en una tabla con dCliente[Cliente].
```

### 05 Descuentos y precio
```dax
Descuento Ponderado % =
1 - DIVIDE ( CALCULATE ( [Venta Neta], fVentas[Cantidad] > 0 ), CALCULATE ( [Venta Bruta], fVentas[Cantidad] > 0 ) )
-- 1 - venta neta / venta bruta, sin devoluciones.

Monto Descuento = CALCULATE ( [Venta Bruta] - [Venta Neta], fVentas[Cantidad] > 0 )

Venta a Precio Lista =
SUMX ( FILTER ( fVentas, fVentas[Cantidad] > 0 && NOT ISBLANK ( RELATED ( dProducto[PrecioListaBase] ) ) ),
       fVentas[Cantidad] * RELATED ( dProducto[PrecioListaBase] ) )

Precio Realizado vs Lista % =
VAR Neta = SUMX ( FILTER ( fVentas, fVentas[Cantidad] > 0 && NOT ISBLANK ( RELATED ( dProducto[PrecioListaBase] ) ) ), fVentas[VentaNeta] )
RETURN DIVIDE ( Neta, [Venta a Precio Lista] ) - 1
-- Precio neto realizado frente al precio de lista base (negativo = se vende bajo lista).

Margen % sin Descuento =
VAR MontoDesc = CALCULATE ( [Monto Descuento], NOT ISBLANK ( fVentas[CostoUnitario] ) )
RETURN DIVIDE ( [Margen Bruto] + MontoDesc, [Venta con Costo] + MontoDesc )

Impacto Descuento en Margen = [Margen Bruto %] - [Margen % sin Descuento]
-- Puntos de margen que se pierden por descuentos.
```

### 06 Precio / Volumen / Mezcla (periodo comparable)
```dax
Variación Venta AA = [Venta Neta] - [Venta AA]

Ef Precio =
SUMX ( VALUES ( dProducto[ProductoID] ),
    VAR Q1 = [Unidades]  VAR R1 = [Venta Neta]
    VAR Q0 = [Unidades AA] VAR R0 = [Venta AA]
    RETURN IF ( Q0 > 0 && Q1 > 0, Q1 * ( DIVIDE ( R1, Q1 ) - DIVIDE ( R0, Q0 ) ) ) )
-- Cambio del precio neto por producto, valorado con las unidades actuales.

Ef Volumen = ( [Unidades] - [Unidades AA] ) * DIVIDE ( [Venta AA], [Unidades AA] )
-- Cambio de unidades totales al precio promedio del año anterior.

Ef Mezcla = [Variación Venta AA] - [Ef Precio] - [Ef Volumen]
-- Cambio por vender una combinación distinta de productos (incluye productos nuevos sin venta el año anterior).
```
Se evalúan con `dFecha[Año] = 2025`. Son medidas no aditivas por fila: el total se calcula sobre el total.

### 07 Calidad de datos
```dax
Filas Recibidas = COUNTROWS ( Calidad_Ventas )
Filas Válidas = CALCULATE ( COUNTROWS ( Calidad_Ventas ), Calidad_Ventas[Estado] = "Válida" )
Filas Descartadas = CALCULATE ( COUNTROWS ( Calidad_Ventas ), Calidad_Ventas[Estado] = "Descartada" )
Filas con Problema = COUNTROWS ( CalidadProblemas )
Monto Recibido = SUM ( Calidad_Ventas[VentaNeta] )
Monto Descartado = CALCULATE ( SUM ( Calidad_Ventas[VentaNeta] ), Calidad_Ventas[Estado] = "Descartada" )
Monto Válido Modelo = CALCULATE ( [Venta Neta], REMOVEFILTERS () )
Diferencia Conciliación = [Monto Recibido] - [Monto Descartado] - [Monto Válido Modelo]
-- Debe ser 0: total recibido - descartado = total cargado en fVentas.
```
Valores esperados: 3,381 recibidas · 18 descartadas · 3,363 válidas · USD 14,110,108.66 − 808,579.68 = 13,301,528.98 · diferencia 0.

### 08 Análisis propuesto implementado: traslado de costos al precio
```dax
Precio Neto Unitario = DIVIDE ( CALCULATE ( [Venta Neta], fVentas[Cantidad] > 0 ), CALCULATE ( [Unidades], fVentas[Cantidad] > 0 ) )
Costo Unitario Promedio = DIVIDE ( CALCULATE ( [Costo], fVentas[Cantidad] > 0 ), CALCULATE ( [Unidades], fVentas[Cantidad] > 0, NOT ISBLANK ( fVentas[CostoUnitario] ) ) )
Var % Precio S2 vs S1 =
VAR S1 = CALCULATE ( [Precio Neto Unitario], dFecha[Semestre] = "S1" )
VAR S2 = CALCULATE ( [Precio Neto Unitario], dFecha[Semestre] = "S2" )
RETURN DIVIDE ( S2 - S1, S1 )
Var % Costo S2 vs S1 =
VAR S1 = CALCULATE ( [Costo Unitario Promedio], dFecha[Semestre] = "S1" )
VAR S2 = CALCULATE ( [Costo Unitario Promedio], dFecha[Semestre] = "S2" )
RETURN DIVIDE ( S2 - S1, S1 )
% Traslado = DIVIDE ( [Var % Precio S2 vs S1], [Var % Costo S2 vs S1] )
-- < 100%: el aumento de costo no se trasladó completo al precio.
```

## 4. Selector de métrica (Modeling > New parameter > Fields)
Nombre `Selector Métrica`, campos: Venta Neta (Monto), Unidades, Margen Bruto (Margen). Equivale a:
```dax
Selector Métrica = {
    ( "Monto", NAMEOF ( [Venta Neta] ), 0 ),
    ( "Unidades", NAMEOF ( [Unidades] ), 1 ),
    ( "Margen", NAMEOF ( [Margen Bruto] ), 2 ) }
```

## 5. Seguridad (Modeling > Manage roles)
- **Vendedor** · tabla `dVendedor`:
```dax
dVendedor[VendedorID] IN
    CALCULATETABLE ( VALUES ( Seguridad[VendedorID] ), Seguridad[Email] = USERPRINCIPALNAME () )
```
- **Gerencia** · sin filtro (ve todo).
- El filtro de dVendedor se propaga a fVentas y fMetas. Probar con **Modeling > View as** (Other user: correo de un vendedor).
- Cambios en la fuerza de ventas: V04 queda sin fila en Seguridad (sin acceso desde su salida); V07 ve solo sus ventas
  desde el 01/07/2025 salvo que el negocio apruebe darle el histórico de V04.

## 6. Preparación para IA
- Descripción en **todas** las medidas (los comentarios `--` de arriba) y en tablas.
- Sinónimos (**Modeling > Q&A setup > Synonyms**): Venta Neta = ventas, facturación, monto, revenue; Unidades = cantidad, piezas, TVs;
  dCliente = cliente, cuenta; dVendedor = vendedor, ejecutivo, asesor; dLinea = línea, gama, categoría; Margen Bruto = utilidad bruta, ganancia.
- Instrucciones para la IA (incluir en el documento):
  > Modelo de ventas B2B de televisores (01/01/2024–15/12/2025). La fecha de corte es 15/12/2025. Compara años siempre con
  > [Venta AA] o [Venta YTD AA] (periodo 01/01–15/12). Para metas usa [Meta]: elige el nivel según el contexto y nunca sumes
  > niveles distintos. El margen solo considera líneas con costo ([Venta con Costo]). Las devoluciones son venta negativa.
  > Para filtrar por línea usa dLinea, no dProducto. No inventes cifras: valida contra las medidas existentes.

## 7. Páginas del dashboard
1. **Resumen ejecutivo**: tarjetas (Venta YTD, Var % YTD AA, Cumplimiento YTD %, Margen Bruto %, Proyección Cierre Mes), línea mensual con
   Selector Métrica + Promedio Móvil 3M, Meta vs Real global con semáforo.
2. **Metas y vendedores**: matriz Vendedor x Mes con Venta, Meta, Cumplimiento % (semáforo), Meta vs Real por línea, tabla de ventas/unidades por vendedor.
3. **Producto y margen**: matriz Línea > Marca > Modelo > Tamaño con Venta, Unidades, Margen $ y %; descuentos por vendedor; traslado de costos (análisis propuesto).
4. **Clientes**: Pareto (barras Venta + línea Venta Acum %), Clase ABC, top clientes, nuevos / recurrentes / perdidos con lista.
5. **Variación 2025 vs 2024**: cascada (waterfall) Venta AA → Ef Precio → Ef Volumen → Ef Mezcla → Venta 2025.
6. **Calidad de datos**: tarjetas de conciliación, barras por TipoProblema y Tratamiento, tabla de filas descartadas.
Filtros comunes: Año, Mes, Vendedor, Línea, Marca, Segmento, Ciudad (panel de slicers sincronizado).

## 8. Cascada de precio / volumen / mezcla
```dax
PasosPVM = DATATABLE ( "Paso", STRING, "Orden", INTEGER,
    { { "Venta 2024 comparable", 1 }, { "Efecto precio", 2 }, { "Efecto volumen", 3 }, { "Efecto mezcla", 4 } } )

Valor PVM =
SWITCH ( SELECTEDVALUE ( PasosPVM[Paso] ),
    "Venta 2024 comparable", [Venta AA],
    "Efecto precio", [Ef Precio], "Efecto volumen", [Ef Volumen], "Efecto mezcla", [Ef Mezcla],
    [Venta Neta] )
```
El código vigente de todas las medidas está en `powerbi/PruebaCSC.SemanticModel/definition/tables/_Medidas.tmdl`.
