"""
Validación independiente - Prueba Analista de Datos Power BI + IA (v2)
Autor: Jeremy Martinez
Calcula fuera de Power BI (Python/pandas) la limpieza de datos y las 13 cifras de control
de la hoja Respuestas. Uso:  python validacion_independiente.py <archivo_prueba.xlsx>

Reglas de limpieza (deben coincidir con Power Query):
  R1  Fechas en texto dd/mm/aaaa -> fecha.
  R2  IDs con espacios / minúsculas -> TRIM + UPPER.
  R3  Duplicados por Factura + LineaFactura -> se conserva la primera ocurrencia
      (los duplicados solo difieren en texto: mayúsculas, espacios, ciudad vacía).
  R4  Líneas con PrecioUnitario = 0 -> se excluyen (no son ventas: muestras / bonificaciones).
  R5  Cantidades atípicas (> 100 unidades; p99 = 42) -> se excluyen (posible error de captura,
      consulta enviada al negocio).
  R6  Devoluciones (cantidad negativa) -> se conservan como venta negativa.
  R7  Atributos descriptivos (cliente, segmento, ciudad, vendedor, marca, línea) se toman de los
      catálogos, no de la tabla de ventas. Vendedor se identifica por VendedorID.
  R8  Producto P057 no existe en el catálogo -> se agrega como producto provisional con los
      atributos de la venta; no tiene costo -> sus líneas quedan fuera del cálculo de margen.
  R9  Costos: traslape P010 (15-30/06/2025) -> prevalece la vigencia más reciente;
      hueco P021 desde 01/07/2025 -> se arrastra el último costo conocido.
  R10 Catálogo de clientes con C023 duplicado -> se conserva una fila, segmento normalizado.
"""
import sys
import pandas as pd
import numpy as np

ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else "prueba.xlsx"
CORTE = pd.Timestamp("2025-12-15")
INI25, INI24, CORTE24 = pd.Timestamp("2025-01-01"), pd.Timestamp("2024-01-01"), pd.Timestamp("2024-12-15")
UMBRAL_ATIPICO = 100

# ---------------- Carga ----------------
v = pd.read_excel(ARCHIVO, "Ventas", dtype=object)
cli = pd.read_excel(ARCHIVO, "Clientes", dtype=object)
prod = pd.read_excel(ARCHIVO, "Productos")
vend = pd.read_excel(ARCHIVO, "Vendedores")
metas = pd.read_excel(ARCHIVO, "Metas", dtype={"Mes": str})
costos = pd.read_excel(ARCHIVO, "Costos")

calidad = []  # (tipo de problema, filas, tratamiento)
recibidas = len(v)
total_recibido = v["VentaNeta"].astype(float).sum()

# R1 fechas
es_texto = v["Fecha"].map(lambda x: isinstance(x, str))
calidad.append(("Fecha en formato texto dd/mm/aaaa", int(es_texto.sum()), "Corregida"))
v["Fecha"] = v["Fecha"].map(lambda x: pd.to_datetime(x, dayfirst=True) if isinstance(x, str) else pd.Timestamp(x))

# R2 IDs
for c in ["ClienteID", "VendedorID", "ProductoID"]:
    sucio = v[c] != v[c].str.strip().str.upper()
    if sucio.sum():
        calidad.append((f"{c} con espacios o minúsculas", int(sucio.sum()), "Corregida"))
    v[c] = v[c].str.strip().str.upper()
for c in ["Cantidad", "PrecioUnitario", "DescuentoPct", "VentaNeta"]:
    v[c] = v[c].astype(float)

# Informativos de texto (se resuelven al usar catálogos)
seg_bad = v["SegmentoCliente"].isna() | (v["SegmentoCliente"] != v["SegmentoCliente"].str.strip().str.title())
calidad.append(("Segmento vacío / mayúsculas / espacios (texto en ventas)", int(seg_bad.sum()), "Corregida vía catálogo"))
calidad.append(("Ciudad vacía (texto en ventas)", int(v["Ciudad"].isna().sum()), "Corregida vía catálogo"))
canon = dict(zip(vend.VendedorID, vend.Vendedor))
vn_bad = v["Vendedor"] != v["VendedorID"].map(canon)
calidad.append(("Nombre de vendedor distinto al catálogo (acentos/espacios/ID)", int(vn_bad.sum()), "Corregida vía catálogo (manda VendedorID)"))
marca_bad = v.merge(prod[["ProductoID", "Marca"]], on="ProductoID", how="left", suffixes=("", "_c"))
calidad.append(("Marca escrita distinto (HiSense)", int((marca_bad.Marca != marca_bad.Marca_c).sum() - marca_bad.Marca_c.isna().sum()), "Corregida vía catálogo"))

# R3 duplicados
dup = v.duplicated(["Factura", "LineaFactura"], keep="first")
calidad.append(("Duplicado Factura + Línea", int(dup.sum()), "Descartada"))
v = v[~dup].copy()

# R4 precio cero
cero = v["PrecioUnitario"] == 0
calidad.append(("Precio unitario 0 (no es venta real)", int(cero.sum()), "Descartada"))
v = v[~cero].copy()

# R5 atípicos
atip = v["Cantidad"] > UMBRAL_ATIPICO
calidad.append((f"Cantidad atípica (> {UMBRAL_ATIPICO} u.)", int(atip.sum()), "Descartada (pendiente confirmación)"))
atipicos = v[atip].copy()
v = v[~atip].copy()

calidad.append(("Devolución (cantidad negativa)", int((v.Cantidad < 0).sum()), "Conservada como venta negativa"))
p057 = ~v["ProductoID"].isin(prod.ProductoID)
calidad.append(("Producto sin catálogo (P057)", int(p057.sum()), "Conservada; producto provisional sin costo"))

# ---------------- Dimensiones ----------------
cli["ClienteID"] = cli["ClienteID"].str.strip().str.upper()
cli["SegmentoCliente"] = cli["SegmentoCliente"].str.strip().str.title()
cli = cli.drop_duplicates("ClienteID")
prod = pd.concat([prod, pd.DataFrame([{"ProductoID": "P057", "SKU": "TV-TCL-QM8-65", "Categoria": "Televisor",
                                        "Marca": "TCL", "Modelo": "QM8", "Tamano": '65"', "LineaNegocio": "Premium",
                                        "PrecioListaBase": np.nan}])], ignore_index=True)
v = v.drop(columns=["Cliente", "SegmentoCliente", "Ciudad", "Vendedor", "SKU", "Marca", "Modelo", "Tamano", "LineaNegocio"])
v = v.merge(cli[["ClienteID", "Cliente", "SegmentoCliente"]], on="ClienteID", how="left")
v = v.merge(prod[["ProductoID", "Marca", "LineaNegocio", "PrecioListaBase"]], on="ProductoID", how="left")
v = v.merge(vend[["VendedorID", "Vendedor"]], on="VendedorID", how="left")

# ---------------- Costos (R9) ----------------
costos = costos.sort_values(["ProductoID", "VigenciaDesde"]).reset_index(drop=True)
sig = costos.groupby("ProductoID")["VigenciaDesde"].shift(-1)
costos["VigenciaHasta"] = np.where(sig.notna() & (sig <= costos["VigenciaHasta"]), sig - pd.Timedelta(days=1), costos["VigenciaHasta"])
costos["VigenciaHasta"] = pd.to_datetime(costos["VigenciaHasta"])
ult = costos.groupby("ProductoID")["VigenciaHasta"].transform("max")
costos.loc[costos["VigenciaHasta"] == ult, "VigenciaHasta"] = pd.Timestamp("2099-12-31")  # arrastre del último costo


def costo_vigente(r):
    c = costos[(costos.ProductoID == r.ProductoID) & (costos.VigenciaDesde <= r.Fecha) & (costos.VigenciaHasta >= r.Fecha)]
    return c.CostoUnitario.iloc[0] if len(c) == 1 else np.nan


v["CostoUnitario"] = v.apply(costo_vigente, axis=1)
v["Costo"] = v["Cantidad"] * v["CostoUnitario"]
v["Margen"] = v["VentaNeta"] - v["Costo"]
v["VentaBruta"] = v["Cantidad"] * v["PrecioUnitario"]

validas = len(v)
total_valido = v["VentaNeta"].sum()

# ---------------- Helpers ----------------
def rango(df, a, b):
    return df[(df.Fecha >= a) & (df.Fecha <= b)]

ytd25, ytd24 = rango(v, INI25, CORTE), rango(v, INI24, CORTE24)
venta25, venta24 = ytd25.VentaNeta.sum(), ytd24.VentaNeta.sum()

def meta_prorrateada(nivel, filtro=None, a=INI25, b=CORTE):
    m = metas[metas.NivelMeta == nivel].copy()
    if filtro is not None:
        m = m[filtro(m)]
    m["ini"] = pd.to_datetime(m.Mes + "-01")
    m["fin"] = m.ini + pd.offsets.MonthEnd(0)
    m = m[(m.ini <= b) & (m.fin >= a)]
    dias_mes = m.fin.dt.day
    dias = (m.fin.clip(upper=b) - m.ini.clip(lower=a)).dt.days + 1
    return (m.MetaVentas * dias / dias_mes).sum()

R = {}
R[1] = venta25
R[2] = ytd25.Cantidad.sum()
R[3] = venta25 / venta24 - 1
meta_glob = meta_prorrateada("Global")
R[4] = venta25 / meta_glob

cump = {}
for vid, nombre in canon.items():
    mt = meta_prorrateada("Vendedor", lambda m, vid=vid: m.ResponsableID == vid)
    if mt > 0:
        cump[nombre] = (ytd25[ytd25.VendedorID == vid].VentaNeta.sum(), mt, ytd25[ytd25.VendedorID == vid].VentaNeta.sum() / mt)
mejor = max(cump, key=lambda k: cump[k][2])
R[5] = (mejor, cump[mejor][2])

con_costo = ytd25[ytd25.CostoUnitario.notna()]
R[6] = con_costo.Margen.sum() / con_costo.VentaNeta.sum()

dic = rango(v, pd.Timestamp("2025-12-01"), CORTE)
proy = dic.VentaNeta.sum() / 15 * 31
meta_dic = metas[(metas.NivelMeta == "Global") & (metas.Mes == "2025-12")].MetaVentas.sum()
R[7] = (proy, proy / meta_dic)

def mpct(df):
    d = df[df.CostoUnitario.notna()]
    return d.groupby("LineaNegocio").apply(lambda g: g.Margen.sum() / g.VentaNeta.sum(), include_groups=False)
s1 = mpct(rango(v, INI25, pd.Timestamp("2025-06-30")))
s2 = mpct(rango(v, pd.Timestamp("2025-07-01"), CORTE))
caida = (s2 - s1)
R[8] = (caida.idxmin(), caida.min() * 100, s1, s2)

pc = ytd25.groupby("ClienteID").VentaNeta.sum().sort_values(ascending=False)
acum = pc.cumsum() / pc.sum()
R[9] = int((acum < 0.8).sum() + 1)

compras = v[v.Cantidad > 0]
c24 = set(compras[compras.Fecha.dt.year == 2024].ClienteID)
rec = set(compras[(compras.Fecha > CORTE - pd.Timedelta(days=180)) & (compras.Fecha <= CORTE)].ClienteID)
perdidos = sorted(c24 - rec)
R[10] = len(perdidos)

R[11] = -ytd25[ytd25.Cantidad < 0].VentaNeta.sum()
sinv = ytd25[ytd25.Cantidad > 0]
R[12] = 1 - sinv.VentaNeta.sum() / sinv.VentaBruta.sum()

# PVM a nivel ProductoID, periodos comparables, precio neto realizado
a = ytd24.groupby("ProductoID").agg(Q0=("Cantidad", "sum"), R0=("VentaNeta", "sum"))
b = ytd25.groupby("ProductoID").agg(Q1=("Cantidad", "sum"), R1=("VentaNeta", "sum"))
t = a.join(b, how="outer").fillna(0)
t["P0"] = np.where(t.Q0 != 0, t.R0 / t.Q0.replace(0, np.nan), np.nan)
t["P1"] = np.where(t.Q1 != 0, t.R1 / t.Q1.replace(0, np.nan), np.nan)
ambos = t[(t.Q0 > 0) & (t.Q1 > 0)]
Q0, Q1, R0, R1 = t.Q0.sum(), t.Q1.sum(), t.R0.sum(), t.R1.sum()
P0 = R0 / Q0
ef_precio = (ambos.Q1 * (ambos.P1 - ambos.P0)).sum()
ef_volumen = (Q1 - Q0) * P0
ef_mezcla = (R1 - R0) - ef_precio - ef_volumen
R[13] = (ef_precio, ef_volumen, ef_mezcla, R1 - R0)

# ---------------- Salida ----------------
if __name__ == "__main__":
    print("== CALIDAD DE DATOS ==")
    for t_, n, trat in calidad:
        print(f"  {t_:<62} {n:>5}  {trat}")
    descart = v_desc = recibidas - validas
    print(f"  Filas recibidas {recibidas} | descartadas {descart} | válidas {validas}")
    print(f"  Total control: recibido {total_recibido:,.2f} - descartado {total_recibido - total_valido:,.2f} = válido {total_valido:,.2f}")
    print(f"  Atípicos descartados: {atipicos[['Fecha','Factura','ClienteID','ProductoID','Cantidad','VentaNeta']].to_dict('records')}")
    print("\n== RESPUESTAS ==")
    print(f" 1 Venta neta 2025 YTD: {R[1]:,.2f}")
    print(f" 2 Unidades netas 2025 YTD: {R[2]:,.0f}")
    print(f" 3 Var % vs 2024 comparable: {R[3]:.4%}  (2024 al 15/12: {venta24:,.2f})")
    print(f" 4 Cumplimiento meta global YTD: {R[4]:.4%}  (meta prorrateada {meta_glob:,.2f})")
    for k, (vt, mt, pct) in sorted(cump.items(), key=lambda x: -x[1][2]):
        print(f"     {k:<18} venta {vt:>14,.2f} meta {mt:>14,.2f} cumpl {pct:.2%}")
    print(f" 5 Mejor vendedor: {R[5][0]} {R[5][1]:.4%}")
    print(f" 6 Margen bruto % 2025 YTD: {R[6]:.4%}  (venta sin costo excluida: {ytd25[ytd25.CostoUnitario.isna()].VentaNeta.sum():,.2f})")
    print(f" 7 Proyección dic: {R[7][0]:,.2f}  cumpl {R[7][1]:.4%} (venta 1-15 dic {dic.VentaNeta.sum():,.2f}, meta {meta_dic:,.2f})")
    print(f" 8 Mayor caída margen: {R[8][0]} {R[8][1]:.2f} p.p.\n   S1:{R[8][2].round(4).to_dict()}\n   S2:{R[8][3].round(4).to_dict()}")
    print(f" 9 Clientes 80%: {R[9]} de {len(pc)}")
    print(f"10 Clientes perdidos: {R[10]} {perdidos}")
    print(f"11 Devoluciones 2025 YTD: {R[11]:,.2f}")
    print(f"12 Descuento ponderado: {R[12]:.4%}")
    print(f"13 PVM: precio {R[13][0]:,.2f} | volumen {R[13][1]:,.2f} | mezcla {R[13][2]:,.2f} | total {R[13][3]:,.2f}")
