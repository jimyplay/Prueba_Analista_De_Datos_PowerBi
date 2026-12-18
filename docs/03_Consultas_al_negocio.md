**Asunto:** Prueba Analista de Datos – Consultas de criterio de negocio (Jeremy Martinez)

Buen día:

Durante la revisión de la data encontré algunos casos que requieren criterio del área comercial. Indico el tratamiento que apliqué de forma provisional; agradeceré confirmar o corregir.

1. **Cantidades atípicas.** Dos líneas muy por encima del resto (el 99% de las líneas tiene 42 unidades o menos):
   FAC-11440 del 22/03/2025, Rest Chitré 04, LG OLED B4 55", 400 unidades, USD 420,188.88; y FAC-12303 del 05/12/2025, Bar La Chorrera 03, Hisense U7N 65", 500 unidades, USD 338,175.90.
   ¿Son ventas reales? *Provisional: excluidas por posible error de captura.*
2. **Líneas con precio 0** (FAC-10458, FAC-11493, FAC-11874). ¿Son muestras, bonificaciones o reposiciones? *Provisional: excluidas de la venta y las unidades.*
3. **Producto P057** (TCL QM8 65", 5 líneas desde oct-2025) no está en el catálogo ni en costos. ¿Cuál es su línea de negocio correcta (la venta dice Premium, pero TCL es Mainstream) y su costo? *Provisional: producto provisional Premium, sin margen.*
4. **Costos.** P010 tiene dos costos vigentes entre el 15 y el 30/06/2025; P021 no tiene costo desde el 01/07/2025. *Provisional: prevalece la vigencia más reciente y se arrastra el último costo conocido de P021.*
5. **Vendedor vs nombre.** Seis líneas tienen un VendedorID que no coincide con el nombre (p. ej. FAC-11931: V01 con "Luis Gomez"). *Provisional: manda el VendedorID.*
6. **Fuerza de ventas y RLS.** Pedro Castillo (V07) atiende desde julio-2025 la cartera de Carlos Batista (V04). ¿Debe ver el histórico de esos clientes o solo sus propias ventas? *Provisional: solo sus ventas; V04 sin acceso.*
7. **Estado del cliente.** Once clientes marcados como "Inactivo" tienen compras en diciembre-2025. ¿El campo está desactualizado? *Provisional: no se usa para filtrar.*
8. **Duplicados.** Trece pares con la misma Factura + Línea e importes iguales (solo cambian textos). *Provisional: se conserva una ocurrencia.*

Saludos,
Jeremy Martinez
