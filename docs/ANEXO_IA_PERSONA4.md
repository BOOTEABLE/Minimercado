# Anexo: Declaración de Uso de Inteligencia Artificial (Persona 4 — Marco Espinosa)

**Herramienta utilizada:** OpenAI Codex (ChatGPT).

**Prompt utilizado (fragmento):**

> “Escribe una prueba con pytest para `VentasService.calcular_carrito` que use `Decimal` y compruebe subtotal, base imponible, IVA y total cuando hay productos con tarifa del 15% y del 0%.”

**Respuesta obtenida:** La IA propuso `test_calculo_tasas_y_round_half_up`, con dos líneas de carrito, una por cada tarifa, y aserciones para los importes esperados.

**Revisión crítica (menos de 100 palabras):** La prueba no es trivial: compara resultados monetarios concretos para subtotal, bases por tarifa, IVA y total, e incluye un precio que verifica el redondeo `ROUND_HALF_UP`. Revisé manualmente los valores esperados y confirmé que la tarifa se toma de `ConfiguracionGeneral`. La prueba comprueba la lógica del servicio, aunque por sí sola no cubre errores de permisos, caja o inventario; esos casos se verifican en pruebas separadas.
