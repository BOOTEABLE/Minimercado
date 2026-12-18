# Plan de Issues en GitHub — Grupo 03 (Tarea T02.03)

Copia y crea estos **25 Issues** en la pestaña **Issues** del repositorio de GitHub (recuerda que el archivo `docs/GITHUB_ISSUES.md` es solo documentación de referencia; la trazabilidad real que revisa la rúbrica son los Issues creados y asignados en GitHub, y al crearlos GitHub asignará su numeración real `#N`, que debes enlazar en commits y PRs).

---

## PERSONA 1 — Arquitectura Base, Seguridad, Auditoría y Parámetros (Emily Ortega)
- [x] **Issue #1: [Tarea 1] Proyecto base, conexión a BD, Swagger y clases ResponseRest / ErrorRest**
  - Etiquetas: `persona-1`, `arquitectura`, `completado`
  - Descripción: Crear proyecto Spring Boot con arquitectura por capas (`model`, `repository`, `service`, `controller`), conexión PostgreSQL + perfil H2, Swagger/OpenAPI 3, `ResponseRest<T>`, `ErrorRest` y `GlobalExceptionHandler`.
- [x] **Issue #2: [Tarea 2] Gestión de Roles y Perfiles con permisos por módulo (RF-01.01)**
  - Etiquetas: `persona-1`, `seguridad`, `completado`
  - Descripción: Implementar CRUD de `roles` con permisos granulares (`lectura`, `creacion`, `modificacion`, `anulacion`) por módulo funcional y datos semilla (`Administrador`, `Cajero`, `Bodeguero`).
- [x] **Issue #3: [Tarea 3] Registro y edición de Usuarios con cédula de 10 dígitos y BCrypt (RF-01.02, RNF-02)**
  - Etiquetas: `persona-1`, `seguridad`, `completado`
  - Descripción: Implementar gestión de `usuarios` validando cédula ecuatoriana de 10 dígitos (algoritmo módulo 10), unicidad de cédula/username, contraseña mínima de 8 caracteres alfanuméricos y cifrado con BCrypt.
- [x] **Issue #4: [Tarea 4] Login/Autenticación con bloqueo al 3er intento y expiración a 15 min (RF-01.03, RNF-02)**
  - Etiquetas: `persona-1`, `seguridad`, `completado`
  - Descripción: Implementar `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout` con JWT de 15 minutos, control de inactividad de 15 minutos y bloqueo automático al 3er intento fallido consecutivo.
- [x] **Issue #5: [Tarea 5] Bitácora de Auditoría y Parámetros Generales del minimercado (RF-01.04, RF-01.09–01.12)**
  - Etiquetas: `persona-1`, `auditoria`, `configuracion`, `completado`
  - Descripción: Implementar servicio inmutable de `auditoria_logs` y endpoints de `configuracion_general` (datos del establecimiento con RUC 13 dígitos, IVA 15%/0%, moneda USD, secuenciales y umbrales de inventario).

---

## PERSONA 2 — Catálogo, Inventario y Kardex
- [ ] **Issue #6: [Tarea 6] CRUD de Categorías y Unidades de medida (RF-01.05)**
  - Etiquetas: `persona-2`, `catalogo`
  - Descripción: Implementar gestión de `categorias` y unidades de medida estándar para clasificar productos del catálogo.
- [ ] **Issue #7: [Tarea 7] CRUD de Productos con SKU/código único, borrado lógico y generador EAN-13 (RF-01.06–01.08, RF-03.11)**
  - Etiquetas: `persona-2`, `catalogo`, `inventario`
  - Descripción: Implementar CRUD de `productos` con validación de unicidad de SKU/código de barras, inactivación lógica y generación de código EAN-13 interno con dígito verificador.
- [ ] **Issue #8: [Tarea 8] Consulta de Stock en tiempo real, ubicación física y alertas de stock bajo/caducidad (RF-03.01, RF-03.03, RF-03.09)**
  - Etiquetas: `persona-2`, `inventario`
  - Descripción: Implementar consulta de stock filtrable por categoría y estado (`Normal`, `Stock Bajo`, `Agotado`), ubicación física por lote/percha y alertas de stock mínimo y caducidad.
- [ ] **Issue #9: [Tarea 9] Servicio de Kardex, actualización de stock sin negativos, toma física y ajustes autorizados (RF-03.02, RF-03.04–03.06)**
  - Etiquetas: `persona-2`, `inventario`, `kardex`
  - Descripción: Implementar `movimientos_kardex`, actualización atómica de stock impidiendo saldos negativos (`CHECK stock >= 0`), toma física y ajustes con aprobación de Administrador y auditoría.
- [ ] **Issue #10: [Tarea 10] Endpoints de impresión e historial de etiquetas de precios (RF-03.10, RF-03.12)**
  - Etiquetas: `persona-2`, `inventario`
  - Descripción: Exponer endpoints con datos estructurados para impresión individual/por recepción de etiquetas y listado de productos con cambios de precio para reimpresión.

---

## PERSONA 3 — Proveedores y Órdenes de Compra / Recepción
- [ ] **Issue #11: [Tarea 11] CRUD de Proveedores con RUC 13 dígitos, unicidad e inactivación lógica (RF-02.01–02.03)**
  - Etiquetas: `persona-3`, `proveedores`
  - Descripción: Implementar CRUD de `proveedores` validando RUC de 13 dígitos, unicidad e inactivación lógica cuando existan órdenes asociadas.
- [ ] **Issue #12: [Tarea 12] Asociación de productos por proveedor y evolución histórica de costos (RF-02.04, RF-02.08)**
  - Etiquetas: `persona-3`, `proveedores`, `compras`
  - Descripción: Vincular productos con costo de referencia y plazo de entrega por proveedor, y consultar el historial de costos unitarios por fecha.
- [ ] **Issue #13: [Tarea 13] Creación de Órdenes de Compra con secuencial y cálculo de subtotal, IVA y total (RF-02.05)**
  - Etiquetas: `persona-3`, `compras`
  - Descripción: Implementar creación de `ordenes_compra` y `detalle_orden_compra` con secuencial único y cálculo automático de subtotal, impuestos y total.
- [ ] **Issue #14: [Tarea 14] Control de estados de Orden de Compra e historial por proveedor (RF-02.06, RF-02.07)**
  - Etiquetas: `persona-3`, `compras`
  - Descripción: Implementar máquina de estados (`Pendiente`, `Enviada`, `Recibida parcialmente`, `Recibida totalmente`, `Anulada`) y consulta cronológica filtrable por fechas y estado.
- [ ] **Issue #15: [Tarea 15] Recepción de Mercancía contra orden con lotes, caducidades, discrepancias e incremento de stock (RF-03.07, RF-03.08)**
  - Etiquetas: `persona-3`, `compras`, `inventario`
  - Descripción: Registrar recepciones parciales/totales con lote, factura, caducidad y discrepancias (`Faltante`, `Sobrante`, `Producto dañado`), actualizando estado de orden e inventario.

---

## PERSONA 4 — Ventas POS, Promociones y Facturación
- [ ] **Issue #16: [Tarea 16] Búsqueda/escaneo de productos para caja validando activo y stock > 0 (RF-04.01)**
  - Etiquetas: `persona-4`, `ventas`
  - Descripción: Implementar búsqueda por código de barras, SKU o nombre validando que el producto esté activo y tenga stock disponible mayor a cero.
- [ ] **Issue #17: [Tarea 17] Cálculo de subtotales, desglose IVA 15%/0%, total y anulación de ítems en proceso (RF-04.02, RF-04.03)**
  - Etiquetas: `persona-4`, `ventas`
  - Descripción: Calcular subtotales, IVA (15%/0%) y totales en tiempo real, y permitir eliminar/anular ítems de la venta en proceso registrando el evento.
- [ ] **Issue #18: [Tarea 18] Descuentos por ítem/total (autorización Admin > 15%) y promociones vigentes (RF-04.04, RF-04.05)**
  - Etiquetas: `persona-4`, `ventas`
  - Descripción: Aplicar descuentos porcentuales o fijos (exigiendo autorización de Administrador/Supervisor si superan el 15%) y promociones vigentes por rango de fechas.
- [ ] **Issue #19: [Tarea 19] Transacción atómica ACID de confirmación de Venta con caja abierta, secuencial y descuento de stock (RF-04.06)**
  - Etiquetas: `persona-4`, `ventas`, `transacciones`
  - Descripción: Confirmar venta en transacción ACID validando turno abierto, asignando secuencial único, descontando stock/Kardex y ejecutando rollback ante error.
- [ ] **Issue #20: [Tarea 20] Generación de comprobante/ticket estructurado con datos fiscales (RF-04.07)**
  - Etiquetas: `persona-4`, `ventas`
  - Descripción: Generar el payload estructurado de comprobante/ticket con datos del establecimiento, secuencial, detalle, impuestos, medio de pago y cliente/Consumidor Final.

---

## PERSONA 5 — Control de Caja, Clientes y Reportes (Carlos Pilatuña)
- [ ] **Issue #21: [Tarea 21] Apertura de caja, bloqueo sin turno y saldo en tiempo real (RF-05.01, RF-05.02)**
  - Etiquetas: `persona-5`, `caja`
  - Descripción: Implementar apertura de `cajas_turno` con base inicial, bloqueo de operaciones si no hay turno abierto y cálculo de saldo en tiempo real considerando retiros autorizados.
- [ ] **Issue #22: [Tarea 22] Pagos simples (efectivo/vuelto, tarjeta/lote) y cobro mixto (RF-05.03, RF-05.04)**
  - Etiquetas: `persona-5`, `caja`, `pagos`
  - Descripción: Implementar registro de `pagos` en efectivo (con vuelto), transferencia, tarjeta (lote de 6 a 12 dígitos) y cobro mixto validando cuadre exacto con el total.
- [ ] **Issue #23: [Tarea 23] Arqueo ciego y cierre definitivo irreversible de turno (RF-05.05, RF-05.06)**
  - Etiquetas: `persona-5`, `caja`, `auditoria`
  - Descripción: Implementar arqueo ciego (`Cuadrado`, `Sobrante`, `Faltante`), auditoría y cierre definitivo con acta secuencial que bloquee modificaciones futuras del turno.
- [ ] **Issue #24: [Tarea 24] CRUD clientes, Consumidor Final (9999999999), historial y preferencias (RF-06.01–06.04)**
  - Etiquetas: `persona-5`, `clientes`
  - Descripción: Implementar gestión de `clientes` con cédula/RUC único, soporte por defecto de Consumidor Final (`9999999999`), historial cronológico y top 5 productos / 3 categorías.
- [ ] **Issue #25: [Tarea 25] Reportes (inventario, ventas, cierre, clientes) con exportación PDF/XLSX (RF-07.01–07.04)**
  - Etiquetas: `persona-5`, `reportes`
  - Descripción: Implementar `ReporteService` y endpoints de consulta/exportación PDF y XLSX para inventario valorizado, ventas por producto/categoría, cierre de caja y ranking de clientes frecuentes (excluyendo `9999999999`).
```[cite: 1, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 28, 31, 40, 42]
