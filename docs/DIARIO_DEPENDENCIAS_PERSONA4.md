# Diario de revisión de dependencias — Persona 4

## 2026-12-19 — Revisión previa a T16

- Rama local activa: `feature/ventas-pos-persona4`.
- Se intentó `git fetch origin` desde la carpeta contenedora, que no es un repositorio. Repetido desde `Minimercado`; la primera ejecución no pudo conectar con GitHub. Tras permitir acceso de red, `git fetch origin` terminó sin salida ni error.
- Ramas visibles después del fetch: `feature/ventas-pos-persona4`, `main`, `origin/main`, `origin/HEAD -> origin/main` y `origin/legacy/java-springboot`. No aparecen ramas identificables de Persona 2 ni Persona 5.
- No hay todavía archivos de modelos, repositorios, servicios ni controladores para productos/Kardex, cajas/turnos o clientes. `docs/schema.sql` sí declara las tablas `productos`, `movimientos_kardex`, `cajas_turno` y `clientes`; esto describe el diseño SQL, pero no confirma que estén implementadas en Python.
- Disponibles en esta rama: `ConfiguracionGeneral` (`app/models/configuracion_general.py`), `Usuario` y los módulos existentes de seguridad, auditoría y configuración. La configuración incluye tarifas de IVA y secuencial de venta.
- `docs/schema.sql` contiene actualmente las tablas compartidas y la definición inicial de ventas y detalle_ventas. Antes de cambiar esas definiciones, se propondrán columnas para estado/anulación, usuario, descuento e IVA por línea y autorización; se añadirá además la propuesta de promociones.

## Dependencias pendientes / interfaces a confirmar

1. **Persona 2 — Productos e inventario:** hacen falta el modelo/tabla y su API concreta para consultar SKU, código de barras, nombre, estado, `stock_actual`, `pvp` e `iva_tarifa`; también la interfaz para descontar stock y registrar un movimiento de Kardex en la misma sesión/transacción. El esquema SQL sugiere esos campos, pero aún no existe implementación de aplicación local.
2. **Persona 5 — Cajas, pagos y clientes:** hacen falta modelos/repositorios y convenciones de campos/estados para validar turno abierto del cajero, vincular cliente o consumidor final y obtener forma de pago para el comprobante. El esquema SQL sugiere `cajas_turno`, `clientes` y `pagos`, sin módulos Python locales.
3. **Persona 1 — Seguridad/configuración/auditoría:** disponibles localmente. La secuencia de venta debe actualizarse dentro de la transacción propia, con bloqueo de fila cuando el backend lo soporte; el repositorio SQLAlchemy local usa modelos existentes.

## Dudas para resolver antes de T16/T19

- ¿Qué valores exactos usa Persona 5 para identificar un turno abierto y cómo se determina el turno vigente de un usuario?
- ¿Qué campos y método de Persona 2 se usarán para la operación atómica de inventario/Kardex? Conviene compartir una `Session` y evitar repositorios cuyo `save()` confirma internamente.
- ¿Qué contrato de pagos expone Persona 5 para que el comprobante pueda mostrar la forma de pago?

## Nota de alcance

No se ha empezado T16 ni se han añadido modelos o interfaces especulativas. Al integrar dependencias ausentes, se aislarán las consultas/operaciones detrás de repositories propios de Persona 4 y las pruebas usarán fixtures compatibles con las interfaces acordadas.
