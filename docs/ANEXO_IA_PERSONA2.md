# Anexo: Declaración de Uso de Inteligencia Artificial (Persona 2 — Dilan Delgado)

**Herramienta utilizada:** OpenAI Codex (GPT-5).

**Prompt utilizado:**
> "Implementa el módulo de catálogo, inventario y Kardex para un minimercado en FastAPI siguiendo Modelo -> Repositorio -> Servicio -> Controlador. Debe usar ResponseRest/ErrorRest, validar SKU y EAN-13, impedir stock negativo, registrar Kardex y preparar etiquetas con historial de precios."

**Respuesta obtenida:**
La IA propuso modelos SQLAlchemy, repositorios, servicios y controladores para categorías, productos, inventario, Kardex y etiquetas. También sugirió cálculos de EAN-13, alertas de caducidad, una transacción para el Kardex y un adaptador para que ventas comparta la sesión del inventario.

**Revisión crítica (95 palabras):**
La propuesta fue revisada antes de integrarla porque una actualización de stock con `commit()` dentro del adaptador de ventas habría roto la atomicidad de la venta. Se corrigió para usar la misma sesión, `with_for_update()` y `flush()` sin confirmar, de modo que un rollback revierta venta, stock, Kardex y auditoría. Se validó que las salidas nunca produzcan saldos negativos tanto en servicio como con restricciones de base de datos. Los routers solo coordinan dependencias y devuelven `ResponseRest`; las reglas de EAN-13, umbrales, precios con IVA, autorización y auditoría permanecen en servicios/repositorios.
