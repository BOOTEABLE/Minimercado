# Anexo IA — Persona 4

Se usó IA para inspeccionar las ramas y los contratos remotos de Persona 5, proponer una integración y apoyar la implementación de los modelos, servicios, controladores y pruebas. Se revisaron a mano los límites de archivos permitidos, la transacción de venta y el formato del secuencial. La rama de Persona 5 se integró conservando ambos grupos de routers en `app/main.py`. Se añadió una fixture mínima de `productos` solo en pruebas porque el modelo de Persona 2 todavía no está en la rama.

## Ejemplos de API

`POST /api/ventas/confirmar` (requiere Bearer; omitir `id_cliente` usa Consumidor Final; el provider de inventario requiere Persona 2):

```json
{"lineas":[{"id_producto":1,"cantidad":2,"precio_unit":"1.25","tarifa_iva":"15.00"}]}
```

```json
{"data":[{"id_venta":1,"id_turno":7,"id_cliente":1,"num_ticket":"001-001-000000001","subtotal":"2.50","descuento":"0.00","iva_total":"0.38","total":"2.88","fecha_hora":"2026-12-19T12:00:00"}],"errors":[]}
```

`GET /api/ventas/1/comprobante` devuelve establecimiento, cajero, cliente, líneas, descuento, IVA, total y pagos estructurados mediante `PagoPortAdapter` cuando la tabla `pagos` está disponible. `VentaService.obtener_por_id(1)` devuelve `Venta` y su `total` como `Decimal`; Persona 5 puede usarlo desde `PagoService`.
