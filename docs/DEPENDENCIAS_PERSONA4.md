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
