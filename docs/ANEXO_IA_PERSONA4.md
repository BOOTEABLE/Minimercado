# Anexo IA — Persona 4

Se usó IA para revisar el estado de las ramas y dependencias locales, proponer contratos `Protocol`, redactar documentación y apoyar la implementación de los servicios, endpoints y pruebas. Se revisaron a mano los límites de archivos permitidos, la transacción compartida, los campos fiscales y las consultas de secuencial. Durante la revisión se corrigió el mapeo ORM del detalle y se añadió una prueba que simula un fallo de Kardex para comprobar rollback de venta, secuencial y stock. La integración real de Persona 2 y Persona 5 queda pendiente de sus contratos y modelos.

## Ejemplos de API

`GET /api/ventas/productos/buscar?nombre=leche` (requiere Bearer):

```json
{"data":[{"id_producto":1,"codigo_barras":"7860000000001","sku":"SKU-01","nombre":"Leche","pvp":"1.25","iva_tarifa":"15.00","stock":8}],"errors":[]}
```

`POST /api/ventas/confirmar` (requiere Bearer; depende de providers de caja/inventario integrados):

```json
{"id_cliente":1,"lineas":[{"id_producto":1,"cantidad":2,"precio_unit":"1.25","tarifa_iva":"15.00"}]}
```

```json
{"data":[{"id_venta":1,"num_ticket":"001-001-000000001","estado":"COMPLETADA","subtotal":"2.50","descuento":"0.00","base_iva_15":"2.50","base_iva_0":"0.00","iva_total":"0.38","total":"2.88","fecha_hora":"2026-12-19T12:00:00"}],"errors":[]}
```

`GET /api/ventas/1/comprobante` devuelve `ResponseRest` con establecimiento, líneas, bases, IVA, total y pagos estructurados; la forma de pago se completa mediante `PagoPort`.
