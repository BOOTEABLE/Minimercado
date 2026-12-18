import os
import tempfile

# Usar BD SQLite temporal aislada antes de importar la app
_tmp_db = os.path.join(tempfile.gettempdir(), "minimercado_test_persona1.db")
if os.path.exists(_tmp_db):
    os.remove(_tmp_db)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def _login_admin(client: TestClient) -> str:
    res = client.post("/api/auth/login", json={"username": "admin", "password": "Admin2026"})
    assert res.status_code == 200
    body = res.json()
    assert body["errors"] == []
    assert body["data"][0]["expira_en_minutos"] == 15
    return body["data"][0]["token"]


def test_swagger_openapi_disponible():
    with TestClient(app) as client:
        res = client.get("/openapi.json")
        assert res.status_code == 200
        assert res.json()["openapi"].startswith("3.")


def test_flujo_completo_persona1():
    with TestClient(app) as client:
        token_admin = _login_admin(client)
        headers = {"Authorization": f"Bearer {token_admin}"}

        # 1. Listar roles semilla (RF-01.01)
        res = client.get("/api/roles", headers=headers)
        assert res.status_code == 200
        assert len(res.json()["data"]) >= 3

        # 2. Crear rol Supervisor
        res = client.post(
            "/api/roles",
            headers=headers,
            json={
                "nombre": "Supervisor",
                "permisos_json": {
                    "ventas": {"lectura": True, "creacion": True, "modificacion": True, "anulacion": True}
                },
                "activo": True,
            },
        )
        assert res.status_code == 201
        id_rol_sup = res.json()["data"][0]["id_rol"]

        # 3. Rechazar cédula inválida (RF-01.02)
        res = client.post(
            "/api/usuarios",
            headers=headers,
            json={
                "id_rol": id_rol_sup,
                "cedula": "1710034064",
                "nombres_completos": "Usuario Invalido",
                "username": "invalido1",
                "password": "Clave2026",
            },
        )
        assert res.status_code == 400
        assert res.json()["errors"][0]["campo"] == "cedula"

        # 4. Registrar usuario válido con BCrypt (RF-01.02, RNF-02)
        res = client.post(
            "/api/usuarios",
            headers=headers,
            json={
                "id_rol": id_rol_sup,
                "cedula": "0926687856",
                "nombres_completos": "Emily Mabel Ortega Constante",
                "username": "eortega",
                "password": "Cajero2026",
            },
        )
        assert res.status_code == 201
        user_data = res.json()["data"][0]
        assert user_data["username"] == "eortega"
        assert "password_hash" not in user_data
        id_usuario = user_data["id_usuario"]

        # 5. Bloqueo automático al 3er intento fallido (RF-01.03, RNF-02)
        for _ in range(3):
            r = client.post("/api/auth/login", json={"username": "eortega", "password": "ClaveMala1"})
            assert r.status_code == 401

        # Incluso con contraseña correcta, debe seguir bloqueada
        r = client.post("/api/auth/login", json={"username": "eortega", "password": "Cajero2026"})
        assert r.status_code == 401
        assert r.json()["errors"][0]["campo"] == "bloqueado"

        # Desbloquear por Admin y verificar login exitoso
        r = client.patch(f"/api/usuarios/{id_usuario}/desbloquear", headers=headers)
        assert r.status_code == 200
        assert r.json()["data"][0]["bloqueado"] is False

        r = client.post("/api/auth/login", json={"username": "eortega", "password": "Cajero2026"})
        assert r.status_code == 200
        assert r.json()["data"][0]["token"]

        # 6. Parámetros generales: impuestos y secuencial (RF-01.09–01.12)
        r = client.put(
            "/api/configuracion/impuestos",
            headers=headers,
            json={
                "moneda": "USD",
                "decimales_moneda": 2,
                "iva_tarifa_general": "15.00",
                "iva_tarifa_cero": "0.00",
            },
        )
        assert r.status_code == 200
        assert float(r.json()["data"][0]["iva_tarifa_general"]) == 15.0

        r = client.post("/api/configuracion/secuenciales/VENTA/siguiente", headers=headers)
        assert r.status_code == 200
        assert r.json()["data"][0]["secuencial"] == "001-001-000000001"

        # 7. Bitácora de auditoría inmutable (RF-01.04)
        r = client.get("/api/auditoria", headers=headers)
        assert r.status_code == 200
        assert len(r.json()["data"]) >= 5
