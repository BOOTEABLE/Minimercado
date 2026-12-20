import os
import tempfile

# Usar BD SQLite temporal aislada si no fue configurada antes (ej. al correr pytest en conjunto con Persona 1)
_tmp_db = os.path.join(tempfile.gettempdir(), "minimercado_test_persona3.db")
if "DATABASE_URL" not in os.environ:
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"

from decimal import Decimal
from fastapi.testclient import TestClient  # noqa: E402
from app.config.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models.categoria import Categoria  # noqa: E402
from app.models.producto import Producto  # noqa: E402


def _seed_producto(sku: str, nombre: str, iva_tarifa: str = "15.00", stock_actual: int = 10) -> int:
    db = SessionLocal()
    try:
        cat = db.query(Categoria).filter(Categoria.nombre == "Abarrotes").first()
        if not cat:
            cat = Categoria(nombre="Abarrotes", unidad_medida="UNIDAD", activo=True)
            db.add(cat)
            db.commit()
            db.refresh(cat)

        prod = db.query(Producto).filter(Producto.sku == sku).first()
        if not prod:
            prod = Producto(
                id_categoria=cat.id_categoria,
                sku=sku,
                nombre=nombre,
                precio_costo=Decimal("1.00"),
                pvp=Decimal("1.75"),
                iva_tarifa=Decimal(iva_tarifa),
                stock_actual=stock_actual,
                stock_minimo=5,
                ubicacion="Percha A1",
                activo=True,
            )
            db.add(prod)
            db.commit()
            db.refresh(prod)
        return prod.id_producto
    finally:
        db.close()


def _login_admin(client: TestClient) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"username": "admin", "password": "Admin2026"})
    assert res.status_code == 200
    token = res.json()["data"][0]["token"]
    return {"Authorization": f"Bearer {token}"}


def test_tarea11_crud_proveedores():
    with TestClient(app) as client:
        # Requiere autenticación
        assert client.get("/api/proveedores").status_code == 401

        headers = _login_admin(client)

        # Rechazar RUC inválido (dígito verificador incorrecto y establecimiento 000)
        for ruc_invalido in ("1790016918001", "1790016919000"):
            r = client.post(
                "/api/proveedores",
                headers=headers,
                json={
                    "ruc": ruc_invalido,
                    "razon_social": "Proveedor Invalido S.A.",
                    "condicion_pago": "Contado",
                },
            )
            assert r.status_code == 400
            assert r.json()["errors"][0]["campo"] == "ruc"

        # Crear proveedor válido con RUC sociedad privada (1790016919001)
        r = client.post(
            "/api/proveedores",
            headers=headers,
            json={
                "ruc": "1790016919001",
                "razon_social": "Distribuidora Alimentos Ecuador S.A.",
                "condicion_pago": "Crédito 30 días",
                "activo": True,
            },
        )
        assert r.status_code == 201
        body = r.json()
        assert body["errors"] == []
        prov = body["data"][0]
        id_prov = prov["id_proveedor"]
        assert prov["ruc"] == "1790016919001"
        assert prov["activo"] is True

        # Rechazar RUC duplicado
        r = client.post(
            "/api/proveedores",
            headers=headers,
            json={
                "ruc": "1790016919001",
                "razon_social": "Duplicado S.A.",
                "condicion_pago": "Contado",
            },
        )
        assert r.status_code == 400
        assert r.json()["errors"][0]["campo"] == "ruc"

        # Actualizar proveedor (RUC persona natural válido: 1710034065001)
        r = client.put(
            f"/api/proveedores/{id_prov}",
            headers=headers,
            json={
                "ruc": "1710034065001",
                "razon_social": "Distribuidora Alimentos Actualizada",
                "condicion_pago": "Crédito 15 días",
                "activo": True,
            },
        )
        assert r.status_code == 200
        assert r.json()["data"][0]["razon_social"] == "Distribuidora Alimentos Actualizada"

        # Buscar por término y listar activos
        r = client.get("/api/proveedores", params={"solo_activos": True, "buscar": "Actualizada"}, headers=headers)
        assert r.status_code == 200
        assert len(r.json()["data"]) == 1

        # Inactivación lógica (DELETE)
        r = client.delete(f"/api/proveedores/{id_prov}", headers=headers)
        assert r.status_code == 200
        assert r.json()["data"][0]["activo"] is False

        # Al filtrar solo activos ya no aparece
        r = client.get("/api/proveedores", params={"solo_activos": True, "buscar": "Actualizada"}, headers=headers)
        assert r.status_code == 200
        assert len(r.json()["data"]) == 0

        # Reactivar y verificar auditoría en módulo PROVEEDORES
        r = client.patch(f"/api/proveedores/{id_prov}/estado", params={"activo": True}, headers=headers)
        assert r.status_code == 200
        assert r.json()["data"][0]["activo"] is True

        r = client.get("/api/auditoria", params={"modulo": "PROVEEDORES"}, headers=headers)
        assert r.status_code == 200
        assert len(r.json()["data"]) >= 4

        # 404 para ID inexistente
        r = client.get("/api/proveedores/99999", headers=headers)
        assert r.status_code == 404


def test_tarea12_asociacion_producto_proveedor_e_historial():
    with TestClient(app) as client:
        headers = _login_admin(client)
        id_prod = _seed_producto("SKU-ARROZ-01", "Arroz Flor 1kg", iva_tarifa="0.00", stock_actual=20)

        # Crear proveedor exclusivo para esta prueba (RUC público válido: 1760001550001)
        r = client.post(
            "/api/proveedores",
            headers=headers,
            json={
                "ruc": "1760001550001",
                "razon_social": "Molinos del Ecuador S.A.",
                "condicion_pago": "Crédito 30 días",
            },
        )
        assert r.status_code == 201
        id_prov = r.json()["data"][0]["id_proveedor"]

        # Asociar producto con costo inicial 1.10 y plazo 4 días
        r = client.post(
            f"/api/proveedores/{id_prov}/productos",
            headers=headers,
            json={
                "id_producto": id_prod,
                "costo_referencia": "1.10",
                "plazo_entrega_dias": 4,
                "observacion": "Tarifa inicial 2026",
            },
        )
        assert r.status_code == 201
        asoc = r.json()["data"][0]
        assert float(asoc["costo_referencia"]) == 1.10
        assert asoc["plazo_entrega_dias"] == 4
        assert asoc["producto_sku"] == "SKU-ARROZ-01"

        # Rechazar asociación duplicada
        r = client.post(
            f"/api/proveedores/{id_prov}/productos",
            headers=headers,
            json={"id_producto": id_prod, "costo_referencia": "1.15", "plazo_entrega_dias": 3},
        )
        assert r.status_code == 400

        # Actualizar costo dos veces y verificar que solo los cambios de costo agregan historial
        r = client.put(
            f"/api/proveedores/{id_prov}/productos/{id_prod}",
            headers=headers,
            json={
                "costo_referencia": "1.25",
                "plazo_entrega_dias": 5,
                "observacion": "Incremento por flete",
            },
        )
        assert r.status_code == 200
        assert float(r.json()["data"][0]["costo_referencia"]) == 1.25

        # Mismo costo, solo cambia plazo: no debe duplicar registro en historial
        r = client.put(
            f"/api/proveedores/{id_prov}/productos/{id_prod}",
            headers=headers,
            json={"costo_referencia": "1.25", "plazo_entrega_dias": 3},
        )
        assert r.status_code == 200

        r = client.put(
            f"/api/proveedores/{id_prov}/productos/{id_prod}",
            headers=headers,
            json={
                "costo_referencia": "1.40",
                "plazo_entrega_dias": 3,
                "observacion": "Ajuste estacional",
            },
        )
        assert r.status_code == 200

        # Consultar listado de productos asociados
        r = client.get(f"/api/proveedores/{id_prov}/productos", headers=headers)
        assert r.status_code == 200
        assert len(r.json()["data"]) == 1

        # Consultar evolución histórica de costos (debe haber 3 registros en orden cronológico)
        r = client.get(f"/api/proveedores/{id_prov}/productos/{id_prod}/historial-costos", headers=headers)
        assert r.status_code == 200
        hist = r.json()["data"]
        assert len(hist) == 3
        assert [float(h["costo_unitario"]) for h in hist] == [1.10, 1.25, 1.40]

        # Consultar historial general del producto entre proveedores
        r = client.get(f"/api/proveedores/productos/{id_prod}/historial-costos", headers=headers)
        assert r.status_code == 200
        assert len(r.json()["data"]) == 3


def test_tarea13_creacion_ordenes_compra_secuencial_iva():
    with TestClient(app) as client:
        headers = _login_admin(client)
        id_prod_iva15 = _seed_producto("SKU-ACEITE-01", "Aceite Vegetal 1L", iva_tarifa="15.00", stock_actual=10)
        id_prod_iva0 = _seed_producto("SKU-LECHE-01", "Leche Entera 1L", iva_tarifa="0.00", stock_actual=15)

        r = client.post(
            "/api/proveedores",
            headers=headers,
            json={
                "ruc": "0990004196001",
                "razon_social": "Comercializadora Guayas S.A.",
                "condicion_pago": "Crédito 30 días",
            },
        )
        assert r.status_code == 201
        id_prov = r.json()["data"][0]["id_proveedor"]

        # Rechazar producto duplicado en la misma orden (no debe consumir secuencial)
        r = client.post(
            "/api/ordenes-compra",
            headers=headers,
            json={
                "id_proveedor": id_prov,
                "detalles": [
                    {"id_producto": id_prod_iva15, "cantidad_solicitada": 2, "precio_costo": "2.00"},
                    {"id_producto": id_prod_iva15, "cantidad_solicitada": 3, "precio_costo": "2.00"},
                ],
            },
        )
        assert r.status_code == 400

        # Crear orden con producto IVA 15% y producto IVA 0%
        # 10 * 2.00 = 20.00 (IVA 15% -> 3.00)
        # 5 * 1.00 = 5.00 (IVA 0% -> 0.00)
        # Subtotal = 25.00, IVA = 3.00, Total = 28.00
        r = client.post(
            "/api/ordenes-compra",
            headers=headers,
            json={
                "id_proveedor": id_prov,
                "detalles": [
                    {"id_producto": id_prod_iva15, "cantidad_solicitada": 10, "precio_costo": "2.00"},
                    {"id_producto": id_prod_iva0, "cantidad_solicitada": 5, "precio_costo": "1.00"},
                ],
            },
        )
        assert r.status_code == 201
        oc = r.json()["data"][0]
        assert oc["secuencial"] == "OC-0000001"
        assert oc["estado"] == "Pendiente"
        assert float(oc["subtotal_iva_general"]) == 20.00
        assert float(oc["subtotal_iva_cero"]) == 5.00
        assert float(oc["subtotal"]) == 25.00
        assert float(oc["iva_total"]) == 3.00
        assert float(oc["total"]) == 28.00
        assert len(oc["detalles"]) == 2

        # Segunda orden debe incrementar secuencial
        r2 = client.post(
            "/api/ordenes-compra",
            headers=headers,
            json={
                "id_proveedor": id_prov,
                "detalles": [
                    {"id_producto": id_prod_iva15, "cantidad_solicitada": 4, "precio_costo": "2.50"},
                ],
            },
        )
        assert r2.status_code == 201
        assert r2.json()["data"][0]["secuencial"] == "OC-0000002"
        assert float(r2.json()["data"][0]["total"]) == 11.50

        # Verificar consulta por ID y auditoría COMPRAS
        r_get = client.get(f"/api/ordenes-compra/{oc['id_orden']}", headers=headers)
        assert r_get.status_code == 200
        assert r_get.json()["data"][0]["secuencial"] == "OC-0000001"

        r_aud = client.get("/api/auditoria", params={"modulo": "COMPRAS"}, headers=headers)
        assert r_aud.status_code == 200
        assert len(r_aud.json()["data"]) >= 2


def test_tarea14_maquina_estados_e_historial_ordenes():
    with TestClient(app) as client:
        headers = _login_admin(client)
        id_prod = _seed_producto("SKU-AZUCAR-01", "Azúcar Morena 1kg", iva_tarifa="0.00", stock_actual=12)

        r = client.post(
            "/api/proveedores",
            headers=headers,
            json={
                "ruc": "0992341578001",
                "razon_social": "Ingenios del Litoral S.A.",
                "condicion_pago": "Crédito 15 días",
            },
        )
        # Si 0992341578001 no pasa módulo 11, usar un RUC ya validado de persona natural distinto
        if r.status_code != 201:
            r = client.post(
                "/api/proveedores",
                headers=headers,
                json={
                    "ruc": "0926687856001",
                    "razon_social": "Ingenios del Litoral S.A.",
                    "condicion_pago": "Crédito 15 días",
                },
            )
        assert r.status_code == 201
        id_prov = r.json()["data"][0]["id_proveedor"]

        # Crear OC 1 y OC 2 en estado Pendiente
        r1 = client.post(
            "/api/ordenes-compra",
            headers=headers,
            json={
                "id_proveedor": id_prov,
                "detalles": [{"id_producto": id_prod, "cantidad_solicitada": 10, "precio_costo": "1.20"}],
            },
        )
        assert r1.status_code == 201
        id_oc1 = r1.json()["data"][0]["id_orden"]

        r2 = client.post(
            "/api/ordenes-compra",
            headers=headers,
            json={
                "id_proveedor": id_prov,
                "detalles": [{"id_producto": id_prod, "cantidad_solicitada": 5, "precio_costo": "1.20"}],
            },
        )
        assert r2.status_code == 201
        id_oc2 = r2.json()["data"][0]["id_orden"]

        # Rechazar transición inválida: Pendiente -> Recibida totalmente
        r = client.patch(
            f"/api/ordenes-compra/{id_oc1}/estado",
            headers=headers,
            json={"estado": "Recibida totalmente"},
        )
        assert r.status_code == 400
        assert r.json()["errors"][0]["campo"] == "estado"

        # Rechazar estado inexistente
        r = client.patch(
            f"/api/ordenes-compra/{id_oc1}/estado",
            headers=headers,
            json={"estado": "Desconocido"},
        )
        assert r.status_code == 400

        # Flujo válido OC1: Pendiente -> Enviada -> Recibida parcialmente -> Recibida totalmente
        r = client.patch(
            f"/api/ordenes-compra/{id_oc1}/estado",
            headers=headers,
            json={"estado": "Enviada", "observacion": "Enviada al correo de ventas"},
        )
        assert r.status_code == 200
        assert r.json()["data"][0]["estado"] == "Enviada"

        r = client.patch(
            f"/api/ordenes-compra/{id_oc1}/estado",
            headers=headers,
            json={"estado": "Recibida parcialmente"},
        )
        assert r.status_code == 200
        assert r.json()["data"][0]["estado"] == "Recibida parcialmente"

        # Rechazar anulación una vez recibida parcialmente
        r = client.patch(
            f"/api/ordenes-compra/{id_oc1}/estado",
            headers=headers,
            json={"estado": "Anulada"},
        )
        assert r.status_code == 400

        r = client.patch(
            f"/api/ordenes-compra/{id_oc1}/estado",
            headers=headers,
            json={"estado": "Recibida totalmente"},
        )
        assert r.status_code == 200
        assert r.json()["data"][0]["estado"] == "Recibida totalmente"

        # Estado final es inmutable
        r = client.patch(
            f"/api/ordenes-compra/{id_oc1}/estado",
            headers=headers,
            json={"estado": "Anulada"},
        )
        assert r.status_code == 400

        # Flujo válido OC2: Pendiente -> Anulada (también inmutable después)
        r = client.patch(
            f"/api/ordenes-compra/{id_oc2}/estado",
            headers=headers,
            json={"estado": "Anulada", "observacion": "Proveedor sin disponibilidad"},
        )
        assert r.status_code == 200
        assert r.json()["data"][0]["estado"] == "Anulada"

        r = client.patch(
            f"/api/ordenes-compra/{id_oc2}/estado",
            headers=headers,
            json={"estado": "Enviada"},
        )
        assert r.status_code == 400

        # Historial filtrable por proveedor, estado y rango de fechas
        r = client.get(f"/api/ordenes-compra/proveedor/{id_prov}", headers=headers)
        assert r.status_code == 200
        assert len(r.json()["data"]) == 2

        r = client.get(
            "/api/ordenes-compra",
            params={"id_proveedor": id_prov, "estado": "Anulada"},
            headers=headers,
        )
        assert r.status_code == 200
        assert len(r.json()["data"]) == 1
        assert r.json()["data"][0]["id_orden"] == id_oc2

        r = client.get(
            "/api/ordenes-compra",
            params={
                "id_proveedor": id_prov,
                "desde": "2020-01-01T00:00:00",
                "hasta": "2030-12-31T23:59:59",
            },
            headers=headers,
        )
        assert r.status_code == 200
        assert len(r.json()["data"]) == 2

        # Rango de fechas inválido debe devolver 400
        r = client.get(
            "/api/ordenes-compra",
            params={"desde": "2030-01-01T00:00:00", "hasta": "2020-01-01T00:00:00"},
            headers=headers,
        )
        assert r.status_code == 400
