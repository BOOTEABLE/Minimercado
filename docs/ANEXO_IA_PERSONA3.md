# Anexo: Declaración de Uso de Inteligencia Artificial (Persona 3 — Carlos Coronel)

**Herramienta utilizada:** Google Antigravity CLI (modelo Gemini).

**Prompt utilizado:**
> "Implementa el servicio de recepción de mercancía en FastAPI (Python) con arquitectura por capas para un minimercado (RF-03.07, RF-03.08), registrando lotes, fechas de caducidad, discrepancias (Faltante, Sobrante, Producto dañado), actualización de estado de la orden de compra e incremento de stock en Kardex."

**Respuesta obtenida:**
La IA generó un endpoint básico en FastAPI que actualizaba el stock directamente desde el controlador usando `HTTPException`, sin validar el estado previo de la orden, sin separar las unidades dañadas del ingreso al inventario y sin registrar la operación en la bitácora de auditoría.

**Revisión crítica (82 palabras):**
La propuesta inicial de la IA mezclaba consultas SQLAlchemy dentro del controlador, lanzaba `HTTPException` en lugar de usar `ResponseRest` y `ErrorRest`, y sumaba al inventario incluso las unidades reportadas como producto dañado. Antes de integrarlo, refactoricé la solución en capas (`models`, `repositories`, `services`, `controllers`), restringí la recepción únicamente a órdenes en estado Enviada o Recibida parcialmente, desconté las unidades dañadas del ingreso a stock, encapsulé la actualización del Kardex en una transacción con rollback ante fallos y registré cada evento en `AuditoriaService`.
