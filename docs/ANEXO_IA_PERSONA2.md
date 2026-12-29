# Anexo: Declaración de Uso de Inteligencia Artificial (Persona 2 — Dilan Delgado)

**Herramienta utilizada:** OpenAI Codex (GPT-5).

**Prompt utilizado:**
> "Implementa el módulo de catálogo, inventario y Kardex para un minimercado en FastAPI siguiendo Modelo -> Repositorio -> Servicio -> Controlador. Debe usar ResponseRest/ErrorRest, validar SKU y EAN-13, impedir stock negativo, registrar Kardex y preparar etiquetas con historial de precios."

**Respuesta obtenida:**
La IA propuso modelos SQLAlchemy, repositorios, servicios y controladores para categorías, productos, inventario, Kardex y etiquetas. También sugirió cálculos de EAN-13, alertas de caducidad, una transacción para el Kardex y un adaptador para que ventas comparta la sesión del inventario.

**Revisión crítica (95 palabras):**
La propuesta fue revisada antes de integrarla porque una actualización de stock con `commit()` dentro del adaptador de ventas habría roto la atomicidad de la venta. Se corrigió para usar la misma sesión, `with_for_update()` y `flush()` sin confirmar, de modo que un rollback revierta venta, stock, Kardex y auditoría. Se validó que las salidas nunca produzcan saldos negativos tanto en servicio como con restricciones de base de datos. Los routers solo coordinan dependencias y devuelven `ResponseRest`; las reglas de EAN-13, umbrales, precios con IVA, autorización y auditoría permanecen en servicios/repositorios.

---

## Anexo Tarea 02.04 — Uso Responsable de IA en Pruebas Unitarias (Persona 2)

### 1. Declaración de Herramienta Utilizada (Numeral 7.4.3)
* **Herramienta:** Gemini (Google)
* **Módulo probado:** `KardexService` (`app/services/kardex_service.py`)

### 2. Prompt Utilizado y Respuesta Obtenida (Numeral 7.4.1)

**Prompt enviado:**
> "Genera una prueba unitaria en Python con pytest y unittest.mock para KardexService que valide que no se permita registrar una salida de inventario cuando la cantidad supera el stock actual."

**Respuesta obtenida de la IA (sin corregir):**
```python
from unittest.mock import MagicMock
from app.services.kardex_service import KardexService

def test_salida_stock_insuficiente():
    kardex_repo = MagicMock()
    producto_repo = MagicMock()
    service = KardexService(kardex_repo, producto_repo)
    try:
        res = service.registrar_movimiento(1, "SALIDA", 100, 1)
        assert res is not None
    except Exception:
        assert True
```

### 3. Revisión Crítica de la Prueba (Numeral 7.4.2)
La prueba generada por la IA ofrecía cobertura aparente y un falso positivo grave: el bloque `try/except Exception: assert True` aprobaba el test ante cualquier fallo inesperado (incluso errores de firma o argumentos) y nunca configuraba `stock_actual` en el mock del producto. Para corregirla y validar realmente la regla de negocio, se eliminó el `try/except`, se configuró `find_producto_for_update.return_value` con `stock_actual=5`, se usó `pytest.raises(BusinessException)` verificando `campo == "cantidad"`, y se comprobó con `guardar_movimiento_atomico.assert_not_called()` que no se persista ningún movimiento inválido.

