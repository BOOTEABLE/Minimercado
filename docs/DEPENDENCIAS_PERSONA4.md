# Dependencias Persona 4

## 2026-12-19 — Preparación

- Rama activa: `feature/ventas-pos-persona4`; estado inicial limpio salvo el diario solicitado por el usuario.
- Ramas locales/remotas visibles: `feature/ventas-pos-persona4`, `main`, `origin/main`, `origin/HEAD -> origin/main`, `origin/legacy/java-springboot`. No se hizo otro fetch porque este plan prohíbe llamadas de red; el fetch previo autorizado se ejecutó antes de recibir este plan.
- No hay modelos Python de Persona 2 ni Persona 5 en esta rama ni en `origin/main` (`git ls-tree -r origin/main app`). `docs/schema.sql` contiene definiciones de tablas, pero no adaptadores de aplicación.
- Pruebas base: `python -m pytest -q` → 5 passed. `pytest -q` directo no está en PATH.
- Contratos externos: `productos`/Kardex, `cajas_turno`, `clientes` y `pagos` quedan detrás de Protocols; pruebas usan fakes. No se crearán sus modelos productivos.

## Mensaje listo para Persona 2

¿Puedes compartir el contrato final de producto (id, código de barras, SKU, nombre, activo, stock_actual, pvp e iva_tarifa) y una operación `descontar_stock(session, id_producto, cantidad, id_usuario, motivo)` que actualice stock y registre Kardex usando la misma `Session`, sin commit propio? Persona 4 encapsula actualmente estas operaciones en `InventarioPort`; confirma el método de búsqueda y el tipo de resultado para conectar un adaptador sin modificar tu módulo.

## Mensaje listo para Persona 5

¿Cuál es el valor exacto que identifica un turno abierto y cómo se obtiene el turno vigente del usuario? Confirma también quién implementa `cajas_turno`, `clientes` y `pagos`: el README asigna cajas/clientes/reportes a Persona 5, mientras `schema.sql` agrupa cajas, pagos y clientes junto a Persona 4. Persona 4 expone `CajaPort`, `ClientePort` y `PagoPort`, sin adaptadores reales hasta acordar el contrato.

## Integración pendiente

- Implementar adaptador de `InventarioPort` en un módulo de integración autorizado, al recibir los modelos y el contrato de Persona 2; debe compartir sesión y no confirmar cambios.
- Implementar adaptadores de `CajaPort`, `ClientePort` y `PagoPort` al recibir modelos y contratos de Persona 5.
- No hay dependencias externas integradas todavía. Las relaciones ORM hacia esas tablas se omiten intencionalmente para que SQLite `create_all` funcione.

## Contratos usados por el código de Persona 4

- `InventarioPort.buscar_producto(codigo, sku, nombre)` entrega productos con `id_producto`, `codigo_barras`, `sku`, `nombre`, `activo`, `stock_actual`, `pvp` e `iva_tarifa`; `obtener_producto(id_producto)` revalida esos datos; `descontar_stock(session, ..., motivo)` debe compartir la sesión de venta y nunca hacer commit.
- `CajaPort.obtener_turno_abierto(id_usuario)` entrega un objeto con `id_turno` o `None`.
- `ClientePort.obtener_o_consumidor_final(identificacion)` y `PagoPort.obtener_pagos_de_venta(id_venta)` quedan definidos para completar integración de cliente y pagos. El endpoint de venta actual recibe `id_cliente`; falta acordar si Persona 5 resolverá ese ID o si la solicitud cambiará a identificación.
- Los providers FastAPI `get_inventario_port`, `get_caja_port` y `get_pago_port` marcan explícitamente el punto para inyectar adaptadores. Hasta integrarlos, esos endpoints responden error de dependencia faltante.

## Resumen de integración restante

La confirmación transaccional y sus pruebas usan un fake de inventario con una tabla `productos` declarada únicamente en `tests/test_persona4.py`; producción no crea esa tabla. Al llegar Persona 2, escribir el adaptador en un módulo de integración autorizado y conectarlo al provider, compartiendo la `Session` para que `rollback()` revierta tanto venta/secuencial como stock/Kardex. Al llegar Persona 5, conectar los providers de caja y pagos y acordar la resolución de cliente/Consumidor Final. El bloqueo de secuencial se implementa con `with_for_update()`; SQLite ignora ese bloqueo, por lo que la garantía concurrente debe verificarse también en PostgreSQL.

## Actualización — integración de Persona 5

- Se integró `origin/feature/persona5-caja-clientes-reportes`: ya están `CajaTurno`, `Cliente`, sus repositorios y servicios. `CajaRepository.get_turno_abierto_by_usuario(id_usuario)` filtra `estado == "ABIERTA"`; `ClienteService.obtener(id_cliente)` y `obtener_o_crear_consumidor_final()` están disponibles.
- El consumidor final se resuelve antes de abrir la transacción de venta porque `ClienteRepository.save()` hace commit interno cuando debe crearlo. Las consultas de cliente existente y turno no escriben.
- `Venta` y `DetalleVenta` usan SQLAlchemy 2.0 (`Mapped`/`mapped_column`) y reflejan únicamente sus columnas de `docs/schema.sql`. Venta tiene FKs a `cajas_turno` y `clientes`; detalle conserva FK a `productos`.
- Persona 2 aún no tiene `Producto` en las ramas examinadas. `tests/test_persona4.py` define un stub de tabla `productos` solo para SQLite. Para ejecutar la app con `Base.metadata.create_all()` fuera de tests hace falta integrar/importar el modelo de Persona 2; si se necesita arrancar antes, la opción temporal es retirar la FK `productos.id_producto` del modelo, dejando `id_producto` como Integer y documentando la FK pendiente.
- `VentaRepository.obtener_por_id()` y `VentaService.obtener_por_id()` están listos; el servicio lanza `ResourceNotFoundException` y devuelve `total` como `Decimal` cuando existe.
- La rama de Persona 5 aún no contiene modelo `Pago`; el router de comprobante conserva el provider `PagoPort` pendiente para cuando exista `PagoService`.
- Issues de Persona 4 #16–#20 siguen abiertos en GitHub. No se cerraron para permitir que el equipo revise y acepte la integración. La consulta no devolvió #21–#25.
- Suite tras integrar Persona 5 y alinear modelos: `python -m pytest -q` → 17 passed; `python -m pytest tests/test_persona4.py -q` → 10 passed.

## Actualización — adaptadores y revisión Persona 5

- Se integró el commit remoto `8f0a29c`, que añade `app/services/adapters.py`. El archivo real se llama `adapters.py` (no `persona5_adapters.py`, como aparece en el mensaje de revisión).
- `venta_controller.py` crea `CajaPortAdapter`, `ClientePortAdapter` y `PagoPortAdapter` mediante dependencias FastAPI con `get_db`. La confirmación acepta `id_cliente`, `identificacion_cliente` o consumidor final; el adaptador valida/resuelve el cliente antes de llamar al servicio de venta.
- `PagoPortAdapter` consulta `pagos` si la tabla está presente y devuelve lista vacía si Persona 5 aún no la ha creado. El endpoint de comprobante ya está conectado al adapter.
- `PromocionesController` delega la creación a `PromocionService` y `PromocionRepository`; el controller no hace `db.add()` ni `db.commit()`.
- `FakeInventario` recibe `db` en su constructor y no usa variable global, por lo que las pruebas son independientes del orden.
- Validación actual: `python -m pytest -q` → 18 passed; `python -m pytest tests/test_persona4.py -q` → 11 passed.
