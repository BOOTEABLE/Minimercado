import os
import tempfile
from decimal import Decimal

# Garantiza BD SQLite temporal aislada si se corre este test solo o junto a test_persona1
if "DATABASE_URL" not in os.environ:
    _tmp_db = os.path.join(tempfile.gettempdir(), "minimercado_test_persona5.db")
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models.categoria import Categoria  # noqa: E402
from app.models.detalle_venta import DetalleVenta  # noqa: E402
from app.models.producto import Producto  # noqa: E402
from app.models.venta import Venta  # noqa: E402
from app.services.adapters import PagoPortAdapter  # noqa: E402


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

        # 5. Consultar preferencias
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


def test_pagos_mixto_vuelto_saldo_caja_y_comprobante():
    # 1. PagoPortAdapter devuelve [] si la tabla 'pagos' no existe aún en un engine aislado
    isolated_engine = create_engine("sqlite:///:memory:")
    with Session(isolated_engine) as isolated_db:
        assert PagoPortAdapter(isolated_db).obtener_pagos_de_venta(1) == []

    # 2. Flujo integrado con TestClient
    with TestClient(app) as client:
        token = _login_admin(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Asegurar Consumidor Final y turno vigente
        r_cf = client.get("/api/clientes/consumidor-final", headers=headers)
        id_cf = r_cf.json()["data"][0]["id_cliente"]

        r_turno = client.get("/api/caja/turnos/vigente", headers=headers)
        if r_turno.status_code != 200:
            r_turno = client.post(
                "/api/caja/turnos/abrir",
                headers=headers,
                json={"terminal_pos": "POS-01", "base_inicial": "50.00"},
            )
        turno_antes = r_turno.json()["data"][0]
        id_turno = turno_antes["id_turno"]
        saldo_antes = Decimal(str(turno_antes["saldo_esperado"]))

        # Crear una venta de prueba de $23.00 directamente en BD
        db = SessionLocal()
        try:
            venta = Venta(
                id_turno=id_turno,
                id_cliente=id_cf,
                num_ticket="001-001-000009999",
                subtotal=Decimal("20.00"),
                descuento=Decimal("0.00"),
                iva_total=Decimal("3.00"),
                total=Decimal("23.00"),
            )
            db.add(venta)
            db.commit()
            db.refresh(venta)
            id_venta = venta.id_venta
        finally:
            db.close()

        # Rechazar tarjeta con referencia inválida (< 6 dígitos)
        r_bad_ref = client.post(
            "/api/pagos/registrar",
            headers=headers,
            json={
                "id_venta": id_venta,
                "pagos": [{"medio_pago": "TARJETA", "monto": "23.00", "referencia": "123"}],
            },
        )
        assert r_bad_ref.status_code == 400

        # Registrar pago mixto: $10.00 TARJETA + $15.00 EFECTIVO (Total $25.00 -> vuelto $2.00, efectivo neto $13.00)
        r_pago = client.post(
            "/api/pagos/registrar",
            headers=headers,
            json={
                "id_venta": id_venta,
                "pagos": [
                    {"medio_pago": "TARJETA", "monto": "10.00", "referencia": "123456"},
                    {"medio_pago": "EFECTIVO", "monto": "15.00"},
                ],
            },
        )
        assert r_pago.status_code == 201
        resumen = r_pago.json()["data"][0]
        assert Decimal(str(resumen["vuelto"])) == Decimal("2.00")
        assert Decimal(str(resumen["efectivo_neto_caja"])) == Decimal("13.00")

        # Verificar que saldo_esperado subió exactamente +13.00 (solo efectivo neto, no los $10 de tarjeta)
        r_turno_despues = client.get("/api/caja/turnos/vigente", headers=headers)
        saldo_despues = Decimal(str(r_turno_despues.json()["data"][0]["saldo_esperado"]))
        assert saldo_despues == saldo_antes + Decimal("13.00")

        # Verificar PagoPortAdapter con tabla poblada
        db = SessionLocal()
        try:
            pagos_adapter = PagoPortAdapter(db).obtener_pagos_de_venta(id_venta)
            assert len(pagos_adapter) == 2
        finally:
            db.close()


def test_arqueo_ciego_y_cierre_definitivo_irreversible():
    with TestClient(app) as client:
        token = _login_admin(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Asegurar turno abierto
        r_vig = client.get("/api/caja/turnos/vigente", headers=headers)
        if r_vig.status_code != 200:
            r_vig = client.post(
                "/api/caja/turnos/abrir",
                headers=headers,
                json={"terminal_pos": "POS-CIEGO", "base_inicial": "50.00"},
            )
        turno_activo = r_vig.json()["data"][0]
        id_turno = turno_activo["id_turno"]
        esperado_real = Decimal(str(turno_activo["saldo_esperado"]))

        # 1. Vista de arqueo ciego NO debe filtrar saldo_esperado
        r_ciego = client.get("/api/caja/turnos/vigente/ciego", headers=headers)
        assert r_ciego.status_code == 200
        datos_ciegos = r_ciego.json()["data"][0]
        assert "saldo_esperado" not in datos_ciegos
        assert datos_ciegos["id_turno"] == id_turno

        # 2. Cierre con faltante de $3.00 respecto al saldo_esperado real
        declarado = esperado_real - Decimal("3.00")
        r_cierre = client.post(
            "/api/caja/turnos/cerrar",
            headers=headers,
            json={
                "saldo_declarado": str(declarado),
                "observacion": "Arqueo ciego de fin de jornada",
            },
        )
        assert r_cierre.status_code == 200
        cerrado = r_cierre.json()["data"][0]
        assert cerrado["estado"] == "CERRADA"
        assert Decimal(str(cerrado["diferencia"])) == Decimal("-3.00")
        assert cerrado["tipo_resultado"] == "FALTANTE"
        assert cerrado["num_cierre"] is not None

        # 3. Irreversibilidad: intentar volver a cerrar el mismo turno por ID debe fallar (400)
        r_recierre = client.post(
            f"/api/caja/turnos/{id_turno}/cerrar",
            headers=headers,
            json={"saldo_declarado": str(esperado_real)},
        )
        assert r_recierre.status_code == 400

        # 4. Ya no hay turno vigente abierto
        r_sin_turno = client.get("/api/caja/turnos/vigente", headers=headers)
        assert r_sin_turno.status_code == 400

        # 5. Prueba de cierre por conteo de denominaciones (CUADRADO exacto)
        r_nuevo = client.post(
            "/api/caja/turnos/abrir",
            headers=headers,
            json={"terminal_pos": "POS-02", "base_inicial": "45.50"},
        )
        assert r_nuevo.status_code == 201
        r_cierre_denom = client.post(
            "/api/caja/turnos/cerrar",
            headers=headers,
            json={
                "denominaciones": {"20.00": 2, "5.00": 1, "0.25": 2},
                "observacion": "Conteo por billetes y monedas",
            },
        )
        assert r_cierre_denom.status_code == 200
        cerrado_2 = r_cierre_denom.json()["data"][0]
        assert cerrado_2["tipo_resultado"] == "CUADRADO"
        assert Decimal(str(cerrado_2["diferencia"])) == Decimal("0.00")


def test_reportes_ranking_sin_consumidor_final_y_exportacion_pdf_xlsx():
    with TestClient(app) as client:
        token = _login_admin(client)
        headers = {"Authorization": f"Bearer {token}"}

        # Asegurar Consumidor Final y crear/obtener un cliente nominal real
        r_cf = client.get("/api/clientes/consumidor-final", headers=headers)
        id_cf = r_cf.json()["data"][0]["id_cliente"]

        r_cli = client.post(
            "/api/clientes",
            headers=headers,
            json={
                "identificacion": "1710034065",
                "nombres": "Cliente Frecuente Reporte",
                "direccion": "Quito",
                "telefono": "0991234567",
                "email": "frecuente@test.com",
            },
        )
        if r_cli.status_code in (200, 201):
            id_nominal = r_cli.json()["data"][0]["id_cliente"]
        else:
            r_busq = client.get("/api/clientes/identificacion/1710034065", headers=headers)
            id_nominal = r_busq.json()["data"][0]["id_cliente"]

        # Asegurar un turno para asociar ventas de prueba
        r_turno = client.get("/api/caja/turnos/vigente", headers=headers)
        if r_turno.status_code != 200:
            r_turno = client.post(
                "/api/caja/turnos/abrir",
                headers=headers,
                json={"terminal_pos": "POS-REP", "base_inicial": "30.00"},
            )
        id_turno = r_turno.json()["data"][0]["id_turno"]

        # Insertar Categoría, Producto y Ventas con DetalleVenta real (integración Persona 2 + Persona 4)
        db = SessionLocal()
        try:
            cat = db.query(Categoria).filter(Categoria.nombre == "Lácteos Reporte").first()
            if not cat:
                cat = Categoria(nombre="Lácteos Reporte", unidad_medida="UNIDAD", activo=True)
                db.add(cat)
                db.flush()

            prod = db.query(Producto).filter(Producto.sku == "SKU-REP-001").first()
            if not prod:
                prod = Producto(
                    id_categoria=cat.id_categoria,
                    sku="SKU-REP-001",
                    codigo_barras="7861000099991",
                    nombre="Leche Entera 1L Reporte",
                    precio_costo=Decimal("0.80"),
                    pvp=Decimal("1.10"),
                    iva_tarifa=Decimal("0.00"),
                    stock_actual=10,
                    stock_minimo=3,
                    activo=True,
                )
                db.add(prod)
                db.flush()

            v_cf = Venta(
                id_turno=id_turno,
                id_cliente=id_cf,
                num_ticket="001-001-000088881",
                subtotal=Decimal("500.00"),
                descuento=Decimal("0.00"),
                iva_total=Decimal("0.00"),
                total=Decimal("500.00"),
            )
            v_nom = Venta(
                id_turno=id_turno,
                id_cliente=id_nominal,
                num_ticket="001-001-000088882",
                subtotal=Decimal("40.00"),
                descuento=Decimal("0.00"),
                iva_total=Decimal("6.00"),
                total=Decimal("46.00"),
            )
            db.add_all([v_cf, v_nom])
            db.flush()

            detalle_kwargs = {
                "id_venta": v_nom.id_venta,
                "id_producto": prod.id_producto,
                "cantidad": 4,
                "precio_unit": Decimal("10.00"),
            }
            if hasattr(DetalleVenta, "base_imponible"):
                detalle_kwargs.update(
                    {
                        "tarifa_iva": Decimal("15.00"),
                        "descuento": Decimal("0.00"),
                        "base_imponible": Decimal("40.00"),
                        "iva": Decimal("6.00"),
                        "nombre_producto": prod.nombre,
                        "sku_producto": prod.sku,
                    }
                )
            db.add(DetalleVenta(**detalle_kwargs))
            db.commit()
        finally:
            db.close()

        # 1. Ranking de clientes NO debe incluir a Consumidor Final (9999999999)
        r_rank = client.get("/api/reportes/clientes/ranking", headers=headers)
        assert r_rank.status_code == 200
        ranking = r_rank.json()["data"]
        identificaciones = {item["identificacion"] for item in ranking}
        assert "9999999999" not in identificaciones
        assert "1710034065" in identificaciones

        # 2. Inventario valorizado (10 uds * $0.80 = $8.00 costo; 10 uds * $1.10 = $11.00 PVP)
        r_inv = client.get("/api/reportes/inventario", headers=headers)
        assert r_inv.status_code == 200
        inv_data = r_inv.json()["data"][0]
        assert inv_data["modulo_integrado"] is True
        assert Decimal(str(inv_data["valorizado_total_costo"])) >= Decimal("8.00")
        assert Decimal(str(inv_data["valorizado_total_pvp"])) >= Decimal("11.00")

        # 3. Ventas por producto y por categoría ($40.00 base + $6.00 IVA = $46.00)
        r_vprod = client.get("/api/reportes/ventas/productos", headers=headers)
        assert r_vprod.status_code == 200
        prod_item = next((p for p in r_vprod.json()["data"] if p["sku"] == "SKU-REP-001"), None)
        assert prod_item is not None
        assert prod_item["unidades_vendidas"] >= 4
        assert Decimal(str(prod_item["total_vendido"])) >= Decimal("46.00")

        r_vcat = client.get("/api/reportes/ventas/categorias", headers=headers)
        assert r_vcat.status_code == 200
        assert any(c["categoria"] == "Lácteos Reporte" for c in r_vcat.json()["data"])

        # 4. Reportes generales de ventas y cierres
        r_ventas = client.get("/api/reportes/ventas", headers=headers)
        assert r_ventas.status_code == 200
        assert len(r_ventas.json()["data"][0]["por_producto"]) >= 1
        assert len(r_ventas.json()["data"][0]["por_categoria"]) >= 1
        assert client.get("/api/reportes/cierres", headers=headers).status_code == 200

        # 5. Exportación real en PDF (%PDF) y Excel (PK) incluyendo los nuevos reportes integrados
        for endpoint in (
            "/api/reportes/ventas/exportar?formato=pdf",
            "/api/reportes/inventario/exportar?formato=pdf",
            "/api/reportes/ventas-productos/exportar?formato=pdf",
        ):
            r_pdf = client.get(endpoint, headers=headers)
            assert r_pdf.status_code == 200
            assert r_pdf.headers["content-type"] == "application/pdf"
            assert r_pdf.content.startswith(b"%PDF")

        for endpoint in (
            "/api/reportes/clientes/exportar?formato=xlsx",
            "/api/reportes/inventario/exportar?formato=xlsx",
            "/api/reportes/ventas-categorias/exportar?formato=xlsx",
        ):
            r_xlsx = client.get(endpoint, headers=headers)
            assert r_xlsx.status_code == 200
            assert "spreadsheetml.sheet" in r_xlsx.headers["content-type"]
            assert r_xlsx.content.startswith(b"PK")