import os
import tempfile

# Usar BD SQLite temporal aislada si no fue configurada antes (ej. al correr pytest en conjunto con Persona 1)
_tmp_db = os.path.join(tempfile.gettempdir(), "minimercado_test_persona3.db")
if "DATABASE_URL" not in os.environ:
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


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
