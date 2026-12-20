import os
import tempfile

# Garantiza BD SQLite temporal aislada si se corre este test solo o junto a test_persona1
if "DATABASE_URL" not in os.environ:
    _tmp_db = os.path.join(tempfile.gettempdir(), "minimercado_test_persona5.db")
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def _login_admin(client: TestClient) -> str:
    res = client.post("/api/auth/login", json={"username": "admin", "password": "Admin2026"})
    assert res.status_code == 200
    return res.json()["data"][0]["token"]


def test_clientes_crud_y_consumidor_final():
    with TestClient(app) as client:
        token = _login_admin(client)
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Obtener o crear Consumidor Final automáticamente (9999999999)
        r_cf = client.get("/api/clientes/consumidor-final", headers=headers)
        assert r_cf.status_code == 200
        cf_data = r_cf.json()["data"][0]
        assert cf_data["identificacion"] == "9999999999"
        assert cf_data["consumidor_final"] is True
        id_cf = cf_data["id_cliente"]

        # 2. Bloquear edición de Consumidor Final
        r_edit_cf = client.put(
            f"/api/clientes/{id_cf}",
            headers=headers,
            json={"identificacion": "1710034065", "nombres": "Intento Cambio"},
        )
        assert r_edit_cf.status_code == 400

        # 3. Rechazar cédula ecuatoriana inválida
        r_bad = client.post(
            "/api/clientes",
            headers=headers,
            json={"identificacion": "1710034064", "nombres": "Cedula Mala"},
        )
        assert r_bad.status_code == 400
        assert r_bad.json()["errors"][0]["campo"] == "identificacion"

        # 4. Crear cliente válido con RUC (1790016919001)
        r_ok = client.post(
            "/api/clientes",
            headers=headers,
            json={"identificacion": "1790016919001", "nombres": "Comercial Andina S.A."},
        )
        assert r_ok.status_code == 201
        id_cli = r_ok.json()["data"][0]["id_cliente"]

        # 5. Consultar preferencias sin que falle aunque no exista aún la tabla ventas
        r_pref = client.get(f"/api/clientes/{id_cli}/preferencias", headers=headers)
        assert r_pref.status_code == 200
        assert r_pref.json()["data"][0]["total_compras"] == 0


def test_caja_apertura_y_turno_vigente():
    with TestClient(app) as client:
        token = _login_admin(client)
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Al inicio el usuario admin no tiene turno abierto -> debe bloquear (400)
        r_sin_turno = client.get("/api/caja/turnos/vigente", headers=headers)
        assert r_sin_turno.status_code == 400

        # 2. Abrir turno en POS-01 con base 50.00
        r_abrir = client.post(
            "/api/caja/turnos/abrir",
            headers=headers,
            json={"terminal_pos": "POS-01", "base_inicial": "50.00"},
        )
        assert r_abrir.status_code == 201
        turno = r_abrir.json()["data"][0]
        assert turno["estado"] == "ABIERTA"
        assert float(turno["saldo_esperado"]) == 50.0

        # 3. Bloquear doble apertura para el mismo usuario
        r_doble = client.post(
            "/api/caja/turnos/abrir",
            headers=headers,
            json={"terminal_pos": "POS-02", "base_inicial": "20.00"},
        )
        assert r_doble.status_code == 400

        # 4. Consultar turno vigente del usuario
        r_vig = client.get("/api/caja/turnos/vigente", headers=headers)
        assert r_vig.status_code == 200
        assert r_vig.json()["data"][0]["id_turno"] == turno["id_turno"]