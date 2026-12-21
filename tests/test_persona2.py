"""Pruebas integradas de Persona 2: catálogo, inventario, Kardex y etiquetas."""

import os
import tempfile
from datetime import date, datetime, timedelta
from decimal import Decimal

# Permite ejecutar este archivo aisladamente sin reutilizar la BD local del proyecto.
_tmp_db = os.path.join(tempfile.gettempdir(), "minimercado_test_persona2.db")
if "DATABASE_URL" not in os.environ:
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"

from fastapi.testclient import TestClient

from app.config.database import SessionLocal
from app.config.security import crear_token_jwt, session_activity_service
from app.main import app
from app.models.recepcion_compra import DetalleRecepcionCompra, RecepcionCompra


def _login_admin(client: TestClient) -> dict[str, str]:
    response = client.post("/api/auth/login", json={"username": "admin", "password": "Admin2026"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['data'][0]['token']}"}


def _crear_categoria_producto(client: TestClient, headers: dict[str, str], sufijo: str) -> tuple[int, dict]:
    categoria = client.post(
        "/api/categorias",
        headers=headers,
        json={"nombre": f"Categoría Persona 2 {sufijo}", "unidad_medida": "UNIDAD"},
    )
    assert categoria.status_code == 201
    id_categoria = categoria.json()["data"][0]["id_categoria"]

    producto = client.post(
        "/api/productos",
        headers=headers,
        json={
            "id_categoria": id_categoria,
            "sku": f"P2-{sufijo}",
            "nombre": f"Producto Persona 2 {sufijo}",
            "pvp": "10.00",
            "iva_tarifa": "15.00",
            "stock_actual": 2,
            "stock_minimo": 5,
            "ubicacion": "Bodega / Pasillo 1 / Percha 2",
        },
    )
    assert producto.status_code == 201
    return id_categoria, producto.json()["data"][0]


def test_tareas6_y7_categorias_productos_y_ean13():
    with TestClient(app) as client:
        assert client.get("/api/categorias").status_code == 401
        headers = _login_admin(client)

        unidades = client.get("/api/categorias/unidades-medida", headers=headers)
        assert unidades.status_code == 200
        assert any(item["codigo"] == "UNIDAD" for item in unidades.json()["data"])

        _, producto = _crear_categoria_producto(client, headers, "T6T7")
        assert len(producto["codigo_barras"]) == 13
        assert producto["codigo_barras"].isdigit()

        duplicado = client.post(
            "/api/productos",
            headers=headers,
            json={
                "id_categoria": producto["id_categoria"],
                "sku": producto["sku"].lower(),
                "nombre": "Producto SKU duplicado",
                "pvp": "1.00",
            },
        )
        assert duplicado.status_code == 400
        assert duplicado.json()["data"] == []
        assert duplicado.json()["errors"][0]["campo"] == "sku"


def test_tareas8_a10_stock_kardex_alertas_y_etiquetas():
    with TestClient(app) as client:
        headers = _login_admin(client)
        _, producto = _crear_categoria_producto(client, headers, "T8T10")
        id_producto = producto["id_producto"]

        stock = client.get("/api/inventario/stock", params={"estado": "Stock Bajo"}, headers=headers)
        assert stock.status_code == 200
        assert any(item["id_producto"] == id_producto for item in stock.json()["data"])

        db = SessionLocal()
        try:
            recepcion = RecepcionCompra(id_orden=1, id_usuario=1, numero_factura="P2-TEST-001", fecha_recepcion=datetime.now())
            db.add(recepcion)
            db.flush()
            db.add(
                DetalleRecepcionCompra(
                    id_recepcion=recepcion.id_recepcion,
                    id_producto=id_producto,
                    lote="P2-LOTE-001",
                    fecha_caducidad=date.today() + timedelta(days=2),
                    cantidad_esperada=3,
                    cantidad_recibida=3,
                    cantidad_ingresada_stock=3,
                    precio_costo=Decimal("4.00"),
                    cantidad_discrepancia=0,
                )
            )
            db.commit()
            id_recepcion = recepcion.id_recepcion
        finally:
            db.close()

        alertas = client.get("/api/inventario/alertas", headers=headers)
        assert alertas.status_code == 200
        assert any(item["tipo"] == "PROXIMO_A_CADUCAR" and item["lote"] == "P2-LOTE-001" for item in alertas.json()["data"])

        movimiento = client.post(
            "/api/kardex/movimientos",
            headers=headers,
            json={"id_producto": id_producto, "tipo": "ENTRADA", "cantidad": 2, "motivo": "Prueba Persona 2"},
        )
        assert movimiento.status_code == 201
        assert movimiento.json()["data"][0]["saldo_anterior"] == 2
        assert movimiento.json()["data"][0]["saldo_resultante"] == 4

        negativo = client.post(
            "/api/kardex/movimientos",
            headers=headers,
            json={"id_producto": id_producto, "tipo": "SALIDA", "cantidad": 5, "motivo": "No permitir negativo"},
        )
        assert negativo.status_code == 400
        assert negativo.json()["errors"][0]["campo"] == "cantidad"

        token, jti, _ = crear_token_jwt(1, "bodeguero-p2", "Bodeguero")
        session_activity_service.registrar_sesion(jti)
        no_admin = client.post(
            "/api/kardex/ajustes",
            headers={"Authorization": f"Bearer {token}"},
            json={"id_producto": id_producto, "cantidad_fisica": 4, "motivo": "No autorizado"},
        )
        assert no_admin.status_code == 403
        assert no_admin.json()["errors"][0]["codigo"] == 403

        actualizado = client.put(
            f"/api/productos/{id_producto}",
            headers=headers,
            json={
                "id_categoria": producto["id_categoria"],
                "sku": producto["sku"],
                "codigo_barras": producto["codigo_barras"],
                "nombre": producto["nombre"],
                "pvp": "12.00",
                "iva_tarifa": "0.00",
                "stock_actual": 4,
                "stock_minimo": 5,
                "activo": True,
            },
        )
        assert actualizado.status_code == 200

        etiqueta = client.get(f"/api/etiquetas-precio/productos/{id_producto}", headers=headers)
        assert etiqueta.status_code == 200
        assert etiqueta.json()["data"][0]["precio_sin_iva"] == "12.00"
        assert etiqueta.json()["data"][0]["precio_con_iva"] == "12.00"

        etiquetas_lote = client.get(f"/api/etiquetas-precio/recepciones/{id_recepcion}", headers=headers)
        assert etiquetas_lote.status_code == 200
        assert etiquetas_lote.json()["data"][0]["lote"] == "P2-LOTE-001"

        historial = client.get("/api/etiquetas-precio/cambios-precio", params={"id_producto": id_producto}, headers=headers)
        assert historial.status_code == 200
        assert historial.json()["data"][0]["pvp_anterior"] == "10.00"
        assert historial.json()["data"][0]["pvp_nuevo"] == "12.00"
