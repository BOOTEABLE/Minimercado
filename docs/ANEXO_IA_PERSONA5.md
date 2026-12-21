# Anexo: Declaración de Uso de Inteligencia Artificial (Persona 5 — [Carlos Pilatuña])

**Herramienta utilizada:** Google Gemini.

**Prompt utilizado:**
> "Implementa en FastAPI y SQLAlchemy 2.0 con arquitectura por capas los servicios de cobro mixto (efectivo, tarjeta y transferencia con cálculo de vuelto), arqueo ciego con cierre irreversible de turno de caja y reportes exportables a PDF y Excel excluyendo al Consumidor Final."

**Respuesta obtenida:**
La IA generó servicios iniciales que ejecutaban `db.commit()` intermedios al actualizar el saldo de caja durante el cobro, exponían `saldo_esperado` en la consulta previa al arqueo, sumaban pagos con tarjeta al efectivo de caja y consultaban directamente la tabla `productos` sin validar si el módulo de inventario estaba integrado.

**Revisión crítica (96 palabras):**
El borrador inicial rompía la atomicidad transaccional y varias reglas de negocio del minimercado. Antes de integrarlo refactoricé `PagoService` y `CajaPortAdapter` para operar sobre la misma sesión SQLAlchemy mediante `db.flush()`, acreditando en `saldo_esperado` únicamente el efectivo neto retenido (`efectivo - vuelto`) con redondeo financiero `ROUND_HALF_UP` y exigiendo referencia numérica de 6 a 12 dígitos en tarjeta o transferencia. Además, creé `CajaTurnoCiegoResponse` para ocultar el saldo esperado durante el arqueo ciego, garanticé irreversibilidad del estado `CERRADA` con auditoría, excluí explícitamente a `9999999999` del ranking y desacoplé `ReporteRepository` mediante `inspect()` para soportar exportación PDF/XLSX sin bloqueos.