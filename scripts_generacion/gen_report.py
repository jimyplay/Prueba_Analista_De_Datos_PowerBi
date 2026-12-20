"""Genera la definición PBIR del reporte PruebaCSC con el estilo de 'Trabajo Github'."""
import json, os, shutil, hashlib, sys

OUT = sys.argv[1]                      # carpeta PruebaCSC.Report generada
REF = '/home/claude/tg/Report'         # reporte de referencia
SCH_V = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
SCH_P = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.2.0/schema.json"
M = "_Medidas"

def uid(*parts):
    return hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()[:20]

def lit(v):
    return {"expr": {"Literal": {"Value": v}}}

def meas(name, entity=M):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}},
            "queryRef": f"{entity}.{name}", "nativeQueryRef": name}

def col(entity, name, active=True):
    d = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}},
         "queryRef": f"{entity}.{name}", "nativeQueryRef": name}
    if active:
        d["active"] = True
    return d

def title_obj(text):
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{text}'")}}]}


# ---- Retícula profesional: 12 columnas, margen 48 px, separación 24 px ----
MG, GUT, NCOL, PW = 48, 24, 12, 1920
CW = (PW - 2 * MG - (NCOL - 1) * GUT) / NCOL        # 130 px
def gx(c): return MG + c * (CW + GUT)
def gw(span): return span * CW + (span - 1) * GUT
HDR_Y, HDR_H = 32, 110          # franja de encabezado
KPI_Y, KPI_H = 166, 176         # fila de indicadores
BODY_Y, BODY_H = 366, 674       # zona de contenido (termina en 1040)
HALF_H = (BODY_H - GUT) / 2

NO_ABREV = {"Filas Recibidas", "Filas Descartadas", "Filas Válidas", "Unidades", "Clientes Activos", "Clientes Nuevos", "Clientes Recurrentes", "Clientes Perdidos", "Clientes 80%", "Diferencia Conciliación"}

class Page:
    def __init__(self, name, display):
        self.name, self.display, self.visuals, self.z = name, display, [], 0
        self.filters = []

    def add(self, vtype, x, y, w, h, query=None, objects=None, title=None, extra=None, vco=None):
        self.z += 1000
        v = {"visualType": vtype, "drillFilterOtherVisuals": True}
        if query:
            v["query"] = query
        if objects:
            v["objects"] = objects
        cont = dict(vco or {})
        if title:
            cont.update(title_obj(title))
        if cont:
            v["visualContainerObjects"] = cont
        name = uid(self.name, vtype, x, y)
        d = {"$schema": SCH_V, "name": name,
             "position": {"x": round(x, 1), "y": round(y, 1), "z": self.z, "height": round(h, 1), "width": round(w, 1), "tabOrder": self.z},
             "visual": v}
        if extra:
            d.update(extra)
        self.visuals.append(d)
        return d

    # --- componentes reutilizables ---
    def header(self, text, sub="Fecha de corte: 15/12/2025 · Cifras en USD"):
        self.add("textbox", gx(0), HDR_Y, gw(6), HDR_H, objects={"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": text, "textStyle": {"fontSize": "36pt", "fontWeight": "bold", "color": "#1B2A41"}}]},
            {"textRuns": [{"value": sub, "textStyle": {"fontSize": "13pt", "color": "#5D6D7E"}}]}]}}]},
            vco={"padding": [{"properties": {"top": lit("12D"), "left": lit("20D")}}]})

    def slicer(self, x, w, entity, column, default=None, single=False, y=HDR_Y + 15, h=80):
        objs = {"data": [{"properties": {"mode": lit("'Dropdown'")}}]}
        if single:
            objs["selection"] = [{"properties": {"strictSingleSelect": lit("true")}}]
        if default is not None:
            objs["general"] = [{"properties": {"filter": {"filter": {
                "Version": 2, "From": [{"Name": "d", "Entity": entity, "Type": 0}],
                "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": column}}],
                                                "Values": [[{"Literal": {"Value": default}}]]}}}]}}}}]
        self.add("slicer", x, y, w, h, query={"queryState": {"Values": {"projections": [col(entity, column)]}}},
                 objects=objs)

    def cards(self, measures, y=None, h=None):
        y = KPI_Y if y is None else y; h = KPI_H if h is None else h
        n = len(measures)
        w = (PW - 2 * MG - (n - 1) * GUT) / n
        for i, m in enumerate(measures):
            name, label = (m, m) if isinstance(m, str) else m
            objs = None
            if name in NO_ABREV:
                objs = {"value": [{"properties": {"displayUnits": lit("1D"), "labelDisplayUnits": lit("1D")},
                                   "selector": {"metadata": f"{M}.{name}"}}]}
            self.add("cardVisual", round(MG + i * (w + GUT), 1), y, round(w, 1), h,
                     query={"queryState": {"Data": {"projections": [meas(name)]}}}, title=label, objects=objs)

    def page_filter(self, entity, column, value):
        self.filters.append({"name": uid(self.name, "pf", column), "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
                             "type": "Categorical", "filter": {"Version": 2, "From": [{"Name": "d", "Entity": entity, "Type": 0}],
                             "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": column}}],
                                                             "Values": [[{"Literal": {"Value": value}}]]}}}]}})

def sort_by_measure(name, direction="Descending"):
    return {"sort": [{"field": {"Measure": {"Expression": {"SourceRef": {"Entity": M}}, "Property": name}}, "direction": direction}], "isDefaultSort": True}

def sort_by_col(entity, name, direction="Ascending"):
    return {"sort": [{"field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}}, "direction": direction}], "isDefaultSort": True}

def semaforo(values_measure, color_measure):
    """Formato condicional de fondo con una medida de color (Field value)."""
    return {"values": [{"properties": {"backColor": {"solid": {"color": {"expr": {"Measure": {
        "Expression": {"SourceRef": {"Entity": M}}, "Property": color_measure}}}}}},
        "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": f"{M}.{values_measure}"}}]}


pages = []

# 1. Resumen ejecutivo ---------------------------------------------------------
p = Page("resumen00000000000001", "Resumen Ejecutivo"); pages.append(p)
p.header("Resumen Ejecutivo")
p.slicer(gx(6), gw(3), "dFecha", "Año", default="2025L", single=True)
p.slicer(gx(9), gw(3), "dLinea", "LineaNegocio")
p.cards([("Venta YTD", "Venta YTD"), ("Var % YTD AA", "Var. vs 2024 comparable"), ("Cumplimiento YTD %", "Cumplimiento meta YTD"),
         ("Margen Bruto %", "Margen bruto %"), ("Proyección Cierre Mes", "Proyección cierre dic-2025")])
p.add("slicer", gx(0), BODY_Y, gw(7), 76, query={"queryState": {"Values": {"projections": [col("Selector Métrica", "Selector Métrica")]}}},
      objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}], "selection": [{"properties": {"strictSingleSelect": lit("true")}}],
               "general": [{"properties": {"filter": {"filter": {"Version": 2, "From": [{"Name": "s", "Entity": "Selector Métrica", "Type": 0}],
                   "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": "Selector Métrica"}}],
                                                   "Values": [[{"Literal": {"Value": "'Monto'"}}]]}}}]}}}}]}, vco={"title": [{"properties": {"show": lit("false")}}]})
p.add("lineChart", gx(0), BODY_Y + 76 + GUT, gw(7), BODY_H - 76 - GUT,
      query={"queryState": {"Category": {"projections": [col("dFecha", "MesInicio")]},
                            "Y": {"projections": [meas("Venta Neta"), meas("Unidades"), meas("Margen Bruto")],
                                  "fieldParameters": [{"parameterExpr": {"Column": {"Expression": {"SourceRef": {"Entity": "Selector Métrica"}}, "Property": "Selector Métrica"}},
                                                       "index": 0, "length": 3}]}},
             "sortDefinition": sort_by_col("dFecha", "MesInicio")},
      objects={"categoryAxis": [{"properties": {"axisType": lit("'Continuous'")}}]},
      title="Evolución mensual (métrica seleccionada)", extra=None)
p.add("clusteredColumnChart", gx(7), BODY_Y, gw(5), BODY_H,
      query={"queryState": {"Category": {"projections": [col("dFecha", "Mes")]},
                            "Y": {"projections": [meas("Venta Neta"), meas("Meta")]}},
             "sortDefinition": sort_by_col("dFecha", "Mes")},
      title="Meta vs Real por mes")

# 2. Metas y vendedores ------------------------------------------------------
p = Page("metas000000000000002", "Metas y Vendedores"); pages.append(p)
p.header("Metas y Vendedores")
p.slicer(gx(6), gw(3), "dFecha", "Año", default="2025L", single=True)
p.slicer(gx(9), gw(3), "dFecha", "Mes")
p.cards([("Venta Neta", "Venta"), ("Meta", "Meta prorrateada"), ("Cumplimiento %", "Cumplimiento"), ("Brecha vs Meta", "Brecha vs meta"), ("Unidades", "Unidades")])
p.add("pivotTable", gx(0), BODY_Y, gw(7), BODY_H,
      query={"queryState": {"Rows": {"projections": [col("dVendedor", "Vendedor")]},
                            "Values": {"projections": [meas("Venta Neta"), meas("Unidades"), meas("Meta"), meas("Cumplimiento %"), meas("Brecha vs Meta")]}},
             "sortDefinition": sort_by_measure("Cumplimiento %")},
      objects={**semaforo("Cumplimiento %", "Semáforo Color"),
               "columnHeaders": [{"properties": {"fontSize": lit("13D")}}], "rowHeaders": [{"properties": {"fontSize": lit("13D")}}],
               "values_": []},
      title="Meta vs Real por vendedor (semáforo: verde ≥100%, amarillo 90-99%, rojo <90%)")
p.add("clusteredBarChart", gx(7), BODY_Y, gw(5), BODY_H,
      query={"queryState": {"Category": {"projections": [col("dLinea", "LineaNegocio")]},
                            "Y": {"projections": [meas("Venta Neta"), meas("Meta")]}}},
      title="Meta vs Real por línea de negocio")

# 3. Producto y margen -------------------------------------------------------
p = Page("producto0000000000003", "Producto y Margen"); pages.append(p)
p.header("Producto, Margen y Descuentos")
p.slicer(gx(6), gw(3), "dFecha", "Año", default="2025L", single=True)
p.slicer(gx(9), gw(3), "dProducto", "Marca")
p.cards([("Margen Bruto", "Margen bruto"), ("Margen Bruto %", "Margen bruto %"), ("Descuento Ponderado %", "Descuento ponderado"),
         ("Impacto Descuento en Margen", "Impacto del descuento en margen"), ("Precio Realizado vs Lista %", "Precio vs lista")])
p.add("pivotTable", gx(0), BODY_Y, gw(7), BODY_H,
      query={"queryState": {"Rows": {"projections": [col("dLinea", "LineaNegocio"), col("dProducto", "Marca"), col("dProducto", "Modelo"), col("dProducto", "Tamano")]},
                            "Values": {"projections": [meas("Venta Neta"), meas("Unidades"), meas("Margen Bruto"), meas("Margen Bruto %")]}}},
      title="Venta y margen por línea, marca, modelo y tamaño")
p.add("clusteredBarChart", gx(7), BODY_Y, gw(5), HALF_H,
      query={"queryState": {"Category": {"projections": [col("dVendedor", "Vendedor")]},
                            "Y": {"projections": [meas("Descuento Ponderado %")]}},
             "sortDefinition": sort_by_measure("Descuento Ponderado %")},
      title="Descuento ponderado por vendedor")
p.add("tableEx", gx(7), BODY_Y + HALF_H + GUT, gw(5), HALF_H,
      query={"queryState": {"Values": {"projections": [col("dProducto", "Marca", active=False), meas("Var % Costo S2 vs S1"), meas("Var % Precio S2 vs S1"), meas("% Traslado"), meas("Margen Bruto %")]}},
             "sortDefinition": sort_by_measure("% Traslado", "Ascending")},
      title="Traslado de costos al precio (S2 vs S1) · análisis propuesto")

# 4. Clientes ------------------------------------------------------------------
p = Page("clientes000000000004", "Clientes"); pages.append(p)
p.header("Clientes")
p.slicer(gx(6), gw(3), "dFecha", "Año", default="2025L", single=True)
p.slicer(gx(9), gw(3), "dCliente", "SegmentoCliente")
p.cards([("Clientes Activos", "Clientes activos"), ("Clientes Nuevos", "Nuevos"), ("Clientes Recurrentes", "Recurrentes"),
         ("Clientes Perdidos", "Perdidos (180 días)"), ("Clientes 80%", "Clientes = 80% venta")])
p.add("lineClusteredColumnComboChart", gx(0), BODY_Y, gw(8), BODY_H,
      query={"queryState": {"Category": {"projections": [col("dCliente", "Cliente")]},
                            "Y": {"projections": [meas("Venta Neta")]},
                            "Y2": {"projections": [meas("Venta Acum % Cliente")]}},
             "sortDefinition": sort_by_measure("Venta Neta")},
      title="Pareto de clientes (venta y % acumulado)")
p.add("tableEx", gx(8), BODY_Y, gw(4), BODY_H,
      query={"queryState": {"Values": {"projections": [col("dCliente", "Cliente", active=False), meas("Clase ABC"), meas("Venta Neta"), meas("Es Cliente Perdido")]}},
             "sortDefinition": sort_by_measure("Venta Neta")},
      title="Clientes: clase ABC y estado")

# 5. Variación 2025 vs 2024 --------------------------------------------------
p = Page("variacion00000000005", "Variación 2025 vs 2024"); pages.append(p)
p.header("Variación 2025 vs 2024", "Periodo comparable 01/01 al 15/12 · Efecto precio, volumen y mezcla")
p.page_filter("dFecha", "Año", "2025L")
p.slicer(gx(9), gw(3), "dLinea", "LineaNegocio")
p.cards([("Venta AA", "Venta 2024 comparable"), ("Venta Neta", "Venta 2025 YTD"), ("Variación Venta AA", "Variación USD"),
         ("Var % AA", "Variación %"), ("Ef Precio", "Efecto precio")])
p.add("waterfallChart", gx(0), BODY_Y, gw(8), BODY_H,
      query={"queryState": {"Category": {"projections": [col("PasosPVM", "Paso")]},
                            "Y": {"projections": [meas("Valor PVM")]}},
             "sortDefinition": sort_by_col("PasosPVM", "Paso")},
      objects={"valueAxis": [{"properties": {"start": lit("6000000D")}}], "labels": [{"properties": {"show": lit("true")}}]},
      title="Puente de variación: 2024 comparable → 2025 YTD (eje desde USD 6 M)")
p.add("tableEx", gx(8), BODY_Y, gw(4), BODY_H,
      query={"queryState": {"Values": {"projections": [col("dLinea", "LineaNegocio", active=False), meas("Variación Venta AA"), meas("Ef Precio"), meas("Ef Volumen"), meas("Ef Mezcla")]}}},
      title="Efectos por línea de negocio")

# 6. Calidad de datos --------------------------------------------------------
p = Page("calidad0000000000006", "Calidad de Datos"); pages.append(p)
p.header("Calidad de Datos", "Filas recibidas, descartadas y corregidas · Total de control conciliado")
p.cards([("Filas Recibidas", "Filas recibidas"), ("Filas Descartadas", "Descartadas"), ("Filas Válidas", "Válidas"),
         ("Monto Recibido", "Monto recibido"), ("Monto Descartado", "Monto descartado"), ("Diferencia Conciliación", "Diferencia conciliación")])
p.add("clusteredBarChart", gx(0), BODY_Y, gw(7), BODY_H,
      query={"queryState": {"Category": {"projections": [col("CalidadProblemas", "TipoProblema")]},
                            "Series": {"projections": [col("CalidadProblemas", "Tratamiento")]},
                            "Y": {"projections": [meas("Registros con Problema")]}},
             "sortDefinition": sort_by_measure("Registros con Problema")},
      title="Problemas por tipo y tratamiento")
tbl = p.add("tableEx", gx(7), BODY_Y, gw(5), BODY_H,
      query={"queryState": {"Values": {"projections": [col("Calidad_Ventas", "FilaOrigen", False), col("Calidad_Ventas", "Factura", False),
                                                       col("Calidad_Ventas", "ProductoID", False), col("Calidad_Ventas", "Cantidad", False),
                                                       col("Calidad_Ventas", "VentaNeta", False), col("Calidad_Ventas", "MotivoDescarte", False)]}}},
      title="Filas descartadas")
tbl["filterConfig"] = {"filters": [{"name": uid("tbl", "estado"), "field": {"Column": {"Expression": {"SourceRef": {"Entity": "Calidad_Ventas"}}, "Property": "Estado"}},
    "type": "Categorical", "filter": {"Version": 2, "From": [{"Name": "c", "Entity": "Calidad_Ventas", "Type": 0}],
    "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": "Estado"}}],
                                    "Values": [[{"Literal": {"Value": "'Descartada'"}}]]}}}]}}]}

# ---------------- escritura ----------------
for pg in pages:
    for v in pg.visuals:  # limpiar claves auxiliares
        v["visual"].get("objects", {}).pop("values_", None)

shutil.rmtree(os.path.join(OUT, "definition", "pages"), ignore_errors=True)
os.makedirs(os.path.join(OUT, "definition", "pages"))
bg_obj = {"background": [{"properties": {"image": {"image": {"name": lit("'fondovangogh.png'"),
            "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": "fondovangogh.png"}}},
            "scaling": lit("'Fill'")}}, "transparency": lit("30D")}}],
          "outspace": [{"properties": {"color": {"solid": {"color": {"expr": {"ThemeDataColor": {"ColorId": 2, "Percent": -0.5}}}}}}}]}
for pg in pages:
    d = os.path.join(OUT, "definition", "pages", pg.name)
    os.makedirs(os.path.join(d, "visuals"))
    page = {"$schema": SCH_P, "name": pg.name, "displayName": pg.display, "displayOption": "FitToPage",
            "height": 1080, "width": 1920, "objects": bg_obj}
    if pg.filters:
        page["filterConfig"] = {"filters": pg.filters}
    json.dump(page, open(os.path.join(d, "page.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for v in pg.visuals:
        os.makedirs(os.path.join(d, "visuals", v["name"]))
        json.dump(v, open(os.path.join(d, "visuals", v["name"], "visual.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
           "pageOrder": [p.name for p in pages], "activePageName": pages[0].name},
          open(os.path.join(OUT, "definition", "pages", "pages.json"), "w", encoding="utf-8"), indent=2)

# recursos: tema y fondo
rr = os.path.join(OUT, "StaticResources", "RegisteredResources")
os.makedirs(rr, exist_ok=True)
shutil.copy("/mnt/user-data/uploads/Proyecto PowerBi Octavio/Tema_Retail.json", os.path.join(rr, "Retail_Panama.json"))
shutil.copy("/mnt/user-data/uploads/Proyecto PowerBi Octavio/fondovangogh.png", os.path.join(rr, "fondovangogh.png"))
rep_path = os.path.join(OUT, "definition", "report.json")
rep = json.load(open(rep_path, encoding="utf-8"))
ver = rep["themeCollection"]["baseTheme"]["reportVersionAtImport"]
rep["themeCollection"]["customTheme"] = {"name": "Retail_Panama.json", "reportVersionAtImport": ver, "type": "RegisteredResources"}
rep["resourcePackages"] = [r for r in rep["resourcePackages"] if r["name"] != "RegisteredResources"] + [{
    "name": "RegisteredResources", "type": "RegisteredResources", "items": [
        {"name": "fondovangogh.png", "path": "fondovangogh.png", "type": "Image"},
        {"name": "Retail_Panama.json", "path": "Retail_Panama.json", "type": "CustomTheme"}]}]
rep.setdefault("objects", {})["outspacePane"] = [{"properties": {"expanded": lit("false")}}]
json.dump(rep, open(rep_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("páginas:", len(pages), "visuales:", sum(len(p.visuals) for p in pages))
