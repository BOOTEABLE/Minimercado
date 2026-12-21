# Anexo: Declaración de Uso de Inteligencia Artificial (Persona 4 — Marco Espinosa)

**Herramienta utilizada:** OpenAI Codex (ChatGPT).

**Prompt utilizado:**

> “Ayúdame con el cálculo del carrito de ventas en FastAPI. Propón una implementación por capas que valide cantidades positivas y calcule subtotal, IVA y total usando `Decimal` y `ResponseRest`.”

**Respuesta obtenida:** La IA propuso separar la lógica de cálculo en el servicio y devolver los importes del carrito mediante el endpoint.

**Revisión crítica:** Revisé la propuesta y la ajusté para usar las tarifas de IVA configuradas, validar stock y precio, y aplicar redondeo monetario a dos decimales. También comprobé el cálculo con pruebas automatizadas.
