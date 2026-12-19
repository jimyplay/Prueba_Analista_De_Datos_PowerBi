# Power Query (M) – Prueba Analista de Datos CSC

Orden de creación en Power Query Editor (**Home > New Source > Blank Query**, luego **Advanced Editor** y pegar).
Las consultas marcadas "no cargar" se desactivan con clic derecho > **Enable load** desmarcado.

| Consulta | Carga | Rol en el modelo |
|---|---|---|
| RutaArchivo | No | Parámetro con la ruta del Excel |
| VentasEtiquetadas | Sí (oculta) → renombrar a **Calidad_Ventas** | Todas las filas recibidas con su estado y motivo |
| CalidadProblemas | Sí | Una fila por (fila origen, tipo de problema) para la página de calidad |
| Costos | Sí (oculta) | Costos con vigencias corregidas |
| fVentas | Sí | Hechos de venta válidos con costo vigente |
| dCliente, dProducto, dVendedor, dLinea | Sí | Dimensiones |
| fMetas | Sí | Metas mensuales con su nivel |
| Seguridad | Sí (oculta) | Correo → VendedorID para RLS |

---

## RutaArchivo (parámetro)
**Home > Manage Parameters > New Parameter** · Name `RutaArchivo` · Type `Text` · Current Value: ruta completa del .xlsx.

## Costos
```m
let
    Origen = Excel.Workbook(File.Contents(RutaArchivo), null, true),
    Hoja = Origen{[Item = "Costos", Kind = "Sheet"]}[Data],
    Enc = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Enc, {{"ProductoID", type text}, {"VigenciaDesde", type date},
            {"VigenciaHasta", type date}, {"CostoUnitario", type number}}),
    Limpio = Table.TransformColumns(Tipos, {{"ProductoID", each Text.Upper(Text.Trim(_)), type text}}),
    Orden = Table.Sort(Limpio, {{"ProductoID", Order.Ascending}, {"VigenciaDesde", Order.Ascending}}),
    // Por producto: si la siguiente vigencia empieza antes de que termine la actual (traslape), se recorta
    // la actual al día anterior; la última vigencia se extiende (arrastre del último costo conocido).
    Grupos = Table.Group(Orden, {"ProductoID"}, {{"T", (t) =>
        let
            n = Table.RowCount(t),
            ConSig = Table.FromColumns(Table.ToColumns(t) & {List.Skip(t[VigenciaDesde], 1) & {null}, {0 .. n - 1}},
                     Table.ColumnNames(t) & {"SigDesde", "i"}),
            Ajuste = Table.AddColumn(ConSig, "AjusteVigencia", each
                if [SigDesde] <> null and [SigDesde] <= [VigenciaHasta] then "Traslape recortado"
                else if [i] = n - 1 and [VigenciaHasta] < #date(2025, 12, 15) then "Último costo arrastrado"
                else null, type nullable text),
            Hasta = Table.AddColumn(Ajuste, "VigenciaHastaAjustada", each
                if [SigDesde] <> null and [SigDesde] <= [VigenciaHasta] then Date.AddDays([SigDesde], -1)
                else if [i] = n - 1 then #date(2099, 12, 31) else [VigenciaHasta], type date)
        in Table.RemoveColumns(Hasta, {"SigDesde", "i"}), type table}}),
    Expandido = Table.ExpandTableColumn(Grupos, "T", {"VigenciaDesde", "VigenciaHasta", "CostoUnitario",
                "AjusteVigencia", "VigenciaHastaAjustada"}),
    TiposFin = Table.TransformColumnTypes(Expandido, {{"VigenciaDesde", type date}, {"VigenciaHasta", type date},
               {"VigenciaHastaAjustada", type date}, {"CostoUnitario", Currency.Type}})
in
    TiposFin
```

## VentasEtiquetadas (cargar como **Calidad_Ventas**)
```m
let
    Origen = Excel.Workbook(File.Contents(RutaArchivo), null, true),
    Hoja = Origen{[Item = "Ventas", Kind = "Sheet"]}[Data],
    Enc = Table.PromoteHeaders(Hoja, [PromoteAllScalars = true]),
    Indice = Table.AddIndexColumn(Enc, "FilaOrigen", 2, 1, Int64.Type),
    // Fechas mixtas: datetime de Excel o texto dd/mm/aaaa
    FlagFecha = Table.AddColumn(Indice, "Corr_FechaTexto", each Value.Is([Fecha], type text), type logical),
    // Texto dd/mm/aaaa se arma a mano; cualquier otro tipo (datetime, date o serial de Excel) con Date.From
    Fecha = Table.AddColumn(FlagFecha, "FechaLimpia", each
        if Value.Is([Fecha], type text)
        then #date(Number.From(Text.End(Text.Trim([Fecha]), 4)), Number.From(Text.Middle(Text.Trim([Fecha]), 3, 2)), Number.From(Text.Start(Text.Trim([Fecha]), 2)))
        else Date.From([Fecha]), type date),
    FlagID = Table.AddColumn(Fecha, "Corr_ClienteID", each [ClienteID] <> Text.Upper(Text.Trim([ClienteID])), type logical),
    IDs = Table.TransformColumns(FlagID, {{"ClienteID", each Text.Upper(Text.Trim(_)), type text},
          {"VendedorID", each Text.Upper(Text.Trim(_)), type text}, {"ProductoID", each Text.Upper(Text.Trim(_)), type text}}),
    Num = Table.TransformColumnTypes(IDs, {{"Factura", type text}, {"LineaFactura", Int64.Type}, {"Cantidad", Int64.Type},
          {"PrecioUnitario", type number}, {"DescuentoPct", type number}, {"VentaNeta", type number}}),
    // Duplicados por Factura + Línea: se numeran las ocurrencias en orden de llegada
    Grupo = Table.Group(Num, {"Factura", "LineaFactura"}, {{"T", each
            Table.AddIndexColumn(Table.Sort(_, {{"FilaOrigen", Order.Ascending}}), "Ocurrencia", 1, 1, Int64.Type), type table}}),
    Exp = Table.ExpandTableColumn(Grupo, "T", List.Difference(Table.ColumnNames(Num), {"Factura", "LineaFactura"}) & {"Ocurrencia"}),
    Motivo = Table.AddColumn(Exp, "MotivoDescarte", each
        if [Ocurrencia] > 1 then "Duplicado Factura + Línea"
        else if [PrecioUnitario] = 0 then "Precio unitario 0 (no es venta real)"
        else if [Cantidad] > 100 then "Cantidad atípica (> 100 u.)"
        else null, type nullable text),
    Estado = Table.AddColumn(Motivo, "Estado", each if [MotivoDescarte] = null then "Válida" else "Descartada", type text),
    Orden = Table.Sort(Estado, {{"FilaOrigen", Order.Ascending}})
in
    Orden
```

## CalidadProblemas
```m
let
    Base = VentasEtiquetadas,
    Vend = Table.Buffer(Table.PromoteHeaders(Excel.Workbook(File.Contents(RutaArchivo), null, true){[Item = "Vendedores", Kind = "Sheet"]}[Data])),
    Prod = Table.Buffer(dProducto),
    NombreVend = Table.AddColumn(Base, "VendCat", each try Vend{[VendedorID = [VendedorID]]}[Vendedor] otherwise null),
    MarcaCat = Table.AddColumn(NombreVend, "MarcaCat", each try Prod{[ProductoID = [ProductoID]]}[Marca] otherwise null),
    P1 = Table.AddColumn(MarcaCat, "p1", each if [Corr_FechaTexto] then "Fecha en texto dd/mm/aaaa" else null),
    P2 = Table.AddColumn(P1, "p2", each if [Corr_ClienteID] then "ClienteID con espacios o minúsculas" else null),
    P3 = Table.AddColumn(P2, "p3", each if [SegmentoCliente] = null or [SegmentoCliente] <> Text.Proper(Text.Trim([SegmentoCliente]))
                                     then "Segmento vacío o mal escrito" else null),
    P4 = Table.AddColumn(P3, "p4", each if [Ciudad] = null then "Ciudad vacía" else null),
    P5 = Table.AddColumn(P4, "p5", each if [Vendedor] <> [VendCat] then "Nombre de vendedor distinto al catálogo" else null),
    P6 = Table.AddColumn(P5, "p6", each if [MarcaCat] <> null and [Marca] <> [MarcaCat] then "Marca mal escrita" else null),
    P7 = Table.AddColumn(P6, "p7", each [MotivoDescarte]),
    P8 = Table.AddColumn(P7, "p8", each if [Estado] = "Válida" and [Cantidad] < 0 then "Devolución (cantidad negativa)" else null),
    P9 = Table.AddColumn(P8, "p9", each if [Estado] = "Válida" and [ProductoID] = "P057" then "Producto fuera de catálogo (P057)" else null),
    Sel = Table.SelectColumns(P9, {"FilaOrigen", "VentaNeta", "p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8", "p9"}),
    Unpiv = Table.UnpivotOtherColumns(Sel, {"FilaOrigen", "VentaNeta"}, "Col", "TipoProblema"),   // descarta nulos
    Trat = Table.AddColumn(Unpiv, "Tratamiento", each
        if [Col] = "p7" then "Descartada"
        else if List.Contains({"p8", "p9"}, [Col]) then "Conservada y documentada"
        else "Corregida", type text),
    Fin = Table.RemoveColumns(Trat, {"Col"})
in
    Fin
```

## fVentas
```m
let
    Validas = Table.SelectRows(VentasEtiquetadas, each [Estado] = "Válida"),
    Sel = Table.SelectColumns(Validas, {"FilaOrigen", "FechaLimpia", "Factura", "LineaFactura", "ClienteID", "VendedorID",
          "ProductoID", "Cantidad", "PrecioUnitario", "DescuentoPct", "VentaNeta"}),
    Ren = Table.RenameColumns(Sel, {{"FechaLimpia", "Fecha"}}),
    // Costo vigente en la fecha de cada venta
    Join = Table.NestedJoin(Ren, {"ProductoID"}, Costos, {"ProductoID"}, "C", JoinKind.LeftOuter),
    Costo = Table.AddColumn(Join, "CostoUnitario", each
        let f = Table.SelectRows([C], (r) => r[VigenciaDesde] <= [Fecha] and r[VigenciaHastaAjustada] >= [Fecha])
        in if Table.IsEmpty(f) then null else f{0}[CostoUnitario], Currency.Type),
    SinC = Table.RemoveColumns(Costo, {"C"}),
    Tipo = Table.AddColumn(SinC, "TipoMovimiento", each if [Cantidad] < 0 then "Devolución" else "Venta", type text),
    Tipos = Table.TransformColumnTypes(Tipo, {{"Fecha", type date}, {"PrecioUnitario", Currency.Type},
            {"VentaNeta", Currency.Type}, {"DescuentoPct", Percentage.Type}})
in
    Tipos
```

## dCliente
```m
let
    Origen = Excel.Workbook(File.Contents(RutaArchivo), null, true),
    Enc = Table.PromoteHeaders(Origen{[Item = "Clientes", Kind = "Sheet"]}[Data], [PromoteAllScalars = true]),
    Limpio = Table.TransformColumns(Enc, {{"ClienteID", each Text.Upper(Text.Trim(_)), type text},
             {"Cliente", Text.Trim, type text}, {"SegmentoCliente", each Text.Proper(Text.Trim(_)), type text},
             {"Ciudad", Text.Trim, type text}, {"Estado", Text.Trim, type text}}),
    SinDup = Table.Distinct(Limpio, {"ClienteID"})   // C023 venía dos veces
in
    SinDup
```

## dProducto
```m
let
    Origen = Excel.Workbook(File.Contents(RutaArchivo), null, true),
    Enc = Table.PromoteHeaders(Origen{[Item = "Productos", Kind = "Sheet"]}[Data], [PromoteAllScalars = true]),
    Limpio = Table.TransformColumns(Enc, {{"ProductoID", each Text.Upper(Text.Trim(_)), type text}}),
    Flag = Table.AddColumn(Limpio, "EsProvisional", each false, type logical),
    // P057 aparece en ventas pero no en el catálogo: se agrega con los atributos de la venta, sin precio de lista
    P057 = #table(Table.ColumnNames(Flag), {{"P057", "TV-TCL-QM8-65", "Televisor", "TCL", "QM8", "65""", "Premium", null, true}}),
    Union = Table.Combine({Flag, P057}),
    Tipos = Table.TransformColumnTypes(Union, {{"SKU", type text}, {"Categoria", type text}, {"Marca", type text},
            {"Modelo", type text}, {"Tamano", type text}, {"LineaNegocio", type text}, {"PrecioListaBase", Currency.Type}}),
    TamNum = Table.AddColumn(Tipos, "TamanoPulgadas", each Number.From(Text.Remove([Tamano], """")), Int64.Type)
in
    TamNum
```
> Nota: la versión final implementada por MCP está en `powerbi/PruebaCSC.SemanticModel` (TMDL); ese es el código vigente.

> En el modelo: ordenar `Tamano` por `TamanoPulgadas` (**Column tools > Sort by column**).

## dVendedor
```m
let
    Origen = Excel.Workbook(File.Contents(RutaArchivo), null, true),
    Enc = Table.PromoteHeaders(Origen{[Item = "Vendedores", Kind = "Sheet"]}[Data], [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Enc, {{"VendedorID", type text}, {"Vendedor", type text}, {"Equipo", type text},
            {"Senioridad", type text}, {"Estado", type text}, {"FechaIngreso", type date}, {"FechaSalida", type date}})
in
    Tipos
```

## dLinea
```m
let
    Fuente = Table.Distinct(Table.SelectColumns(dProducto, {"LineaNegocio"})),
    Orden = Table.AddColumn(Fuente, "OrdenLinea", each
            if [LineaNegocio] = "Premium" then 1 else if [LineaNegocio] = "Mainstream" then 2 else 3, Int64.Type)
in
    Orden
```

## fMetas
```m
let
    Origen = Excel.Workbook(File.Contents(RutaArchivo), null, true),
    Enc = Table.PromoteHeaders(Origen{[Item = "Metas", Kind = "Sheet"]}[Data], [PromoteAllScalars = true]),
    Txt = Table.TransformColumnTypes(Enc, {{"Mes", type text}, {"NivelMeta", type text}, {"ResponsableID", type text},
          {"LineaNegocio", type text}, {"MetaVentas", Currency.Type}}),
    MesFecha = Table.AddColumn(Txt, "MesFecha", each Date.FromText([Mes] & "-01", [Format = "yyyy-MM-dd"]), type date),
    // GLOBAL = sin dimensión: se deja vacío para que no se relacione con ningún vendedor / línea
    Vend = Table.AddColumn(MesFecha, "VendedorID", each if [ResponsableID] = "GLOBAL" then null else [ResponsableID], type nullable text),
    Lin = Table.AddColumn(Vend, "LineaNegocioMeta", each if [LineaNegocio] = "GLOBAL" then null else [LineaNegocio], type nullable text),
    Sel = Table.SelectColumns(Lin, {"MesFecha", "NivelMeta", "VendedorID", "LineaNegocioMeta", "MetaVentas"})
in
    Sel
```

## Seguridad (Home > Enter Data)
| Email | VendedorID |
|---|---|
| ana.perez@empresa.com | V01 |
| luis.gomez@empresa.com | V02 |
| maria.rodriguez@empresa.com | V03 |
| sofia.chen@empresa.com | V05 |
| jorge.morales@empresa.com | V06 |
| pedro.castillo@empresa.com | V07 |

V04 (Carlos Batista, salió el 30/06/2025) no tiene fila: pierde el acceso. Si el negocio confirma que Pedro Castillo
debe ver el histórico de la cartera que heredó de V04, se agrega la fila `pedro.castillo@empresa.com | V04`
sin tocar el modelo (la tabla admite varios vendedores por correo).
