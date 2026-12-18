# Plan de Issues en GitHub — Grupo 03 (Tarea T02.03)

Copia y crea estos **20 Issues** en la pestaña **Issues** del repositorio de GitHub y asigna cada uno al integrante responsable (esto cubre el criterio de rúbrica: *"Repositorio correctamente documentado con los requerimientos, diseño y tareas definidas por usuario"* y *"evidencia participación de todos los integrantes"*).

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
- [ ] **Issue #7: [Tarea 7] CRUD de Productos con SKU/código único, borrado lógico y generador EAN-13 (RF-01.06–01.08, RF-03.11)**
- [ ] **Issue #8: [Tarea 8] Consulta de Stock en tiempo real, ubicación física y alertas de stock bajo/caducidad (RF-03.01, RF-03.03, RF-03.09)**
- [ ] **Issue #9: [Tarea 9] Servicio de Kardex, actualización de stock sin negativos, toma física y ajustes autorizados (RF-03.02, RF-03.04–03.06)**
- [ ] **Issue #10: [Tarea 10] Endpoints de impresión e historial de etiquetas de precios (RF-03.10, RF-03.12)**

---

## PERSONA 3 — Proveedores y Órdenes de Compra / Recepción
- [ ] **Issue #11: [Tarea 11] CRUD de Proveedores con RUC 13 dígitos, unicidad e inactivación lógica (RF-02.01–02.03)**
- [ ] **Issue #12: [Tarea 12] Asociación de productos por proveedor y evolución histórica de costos (RF-02.04, RF-02.08)**
- [ ] **Issue #13: [Tarea 13] Creación de Órdenes de Compra con secuencial y cálculo de subtotal, IVA y total (RF-02.05)**
- [ ] **Issue #14: [Tarea 14] Control de estados de Orden de Compra e historial por proveedor (RF-02.06, RF-02.07)**
- [ ] **Issue #15: [Tarea 15] Recepción de Mercancía contra orden con lotes, caducidades, discrepancias e incremento de stock (RF-03.07, RF-03.08)**

---

## PERSONA 4 — Ventas POS, Promociones y Facturación
- [ ] **Issue #16: [Tarea 16] Búsqueda/escaneo de productos para caja validando activo y stock > 0 (RF-04.01)**
- [ ] **Issue #17: [Tarea 17] Cálculo de subtotales, desglose IVA 15%/0%, total y anulación de ítems en proceso (RF-04.02, RF-04.03)**
- [ ] **Issue #18: [Tarea 18] Descuentos por ítem/total (autorización Admin > 15%) y promociones vigentes (RF-04.04, RF-04.05)**
- [ ] **Issue #19: [Tarea 19] Transacción atómica ACID de confirmación de Venta con caja abierta, secuencial y descuento de stock (RF-04.06)**
- [ ] **Issue #20: [Tarea 20] Generación de comprobante/ticket estructurado con datos fiscales (RF-04.07)**
