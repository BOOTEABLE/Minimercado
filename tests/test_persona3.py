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
