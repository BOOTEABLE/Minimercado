from datetime import date
from decimal import Decimal
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Boolean, Column, Integer, Numeric, String, create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.config.database import Base as ORMBase
from app.models.configuracion_general import ConfiguracionGeneral
from app.models.rol import Rol
from app.services.venta_service import VentaService
from app.exceptions.app_exceptions import ResourceNotFoundException
from app.schemas.venta_schema import ConfirmarVentaRequest
from app.models.usuario import Usuario
from app.models.promocion import Promocion
from app.services.promocion_service import PromocionService
from app.schemas.promocion_schema import PromocionRequest
from app.models.venta import Venta
from app.models.detalle_venta import DetalleVenta
from app.models.caja_turno import CajaTurno
from app.models.cliente import Cliente
from app.models.pago import Pago
from app.models.auditoria_log import AuditoriaLog
from app.config.security import hash_password
from app.exceptions.app_exceptions import ForbiddenException
from app.controllers.ventas_controller import buscar_producto
from app.config.security import CurrentUser
from app.config.database import get_db
from app.config.security import get_current_user
from app.main import app


from app.models.categoria import Categoria
from app.models.producto import Producto as ProductoFixture
from app.services.ventas.ventas_service import VentasService
from app.services.adapters import CajaPortAdapter, InventarioPortAdapter, PagoPortAdapter
from app.models.movimiento_kardex import MovimientoKardex
from app.exceptions.app_exceptions import BusinessException


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    ORMBase.metadata.create_all(engine)
    session = Session(engine)
    session.add(ConfiguracionGeneral(razon_social="Tienda", nombre_comercial="Tienda", ruc="1790016919001", direccion="Centro", telefono="099", iva_tarifa_general=Decimal("15.00"), iva_tarifa_cero=Decimal("0.00"), secuencial_venta=1))
    session.add(Categoria(id_categoria=1, nombre="General", unidad_medida="Unidad", activo=True))
    rol = Rol(id_rol=9, nombre="Cajero", permisos_json={"ventas": {"lectura": True, "creacion": True}}, activo=True)
    session.add(rol)
    session.add(Usuario(id_usuario=9, id_rol=9, cedula="1710034065", nombres_completos="Cajero Prueba", username="cajero-test", password_hash=hash_password("Secreto123"), estado=True, bloqueado=False))
    session.add(Rol(id_rol=10, nombre="Bodeguero", permisos_json={"ventas": {"lectura": False, "creacion": False}}, activo=True))
    session.add(Usuario(id_usuario=10, id_rol=10, cedula="1710034067", nombres_completos="Bodeguero Prueba", username="bodeguero-test", password_hash=hash_password("Secreto123"), estado=True, bloqueado=False))
    session.add(ProductoFixture(id_producto=1, id_categoria=1, codigo_barras="123", sku="SKU1", nombre="Producto", pvp=Decimal("10.00"), iva_tarifa=Decimal("15.00"), stock_actual=5, activo=True))
    session.add(CajaTurno(id_turno=7, id_usuario=9, terminal_pos="POS-1", base_inicial=Decimal("20.00"), saldo_esperado=Decimal("20.00"), estado="ABIERTA"))
    session.add(Cliente(id_cliente=1, identificacion="9999999999", nombres="CONSUMIDOR FINAL", consumidor_final=True))
    session.commit()
    yield session
    session.close()
    ORMBase.metadata.drop_all(engine)


class FakeCaja:
    def obtener_turno_abierto(self, id_usuario):
        return SimpleNamespace(id_turno=7)


class FakeInventario:
    def __init__(self, db=None, falla=False):
        self.db = db
        self.falla = falla

    def obtener_producto(self, id_producto):
        return self.db.get(ProductoFixture, id_producto)

    def buscar_producto(self, **kwargs):
        return [
            SimpleNamespace(id_producto=1, codigo_barras="123", sku="SKU1", nombre="Producto Leche", pvp=Decimal("10.00"), iva_tarifa=Decimal("15.00"), stock_actual=5, activo=True),
            SimpleNamespace(id_producto=2, codigo_barras="222", sku="SKU2", nombre="Producto inactivo", pvp=Decimal("2.00"), iva_tarifa=Decimal("0.00"), stock_actual=4, activo=False),
            SimpleNamespace(id_producto=3, codigo_barras="333", sku="SKU3", nombre="Producto agotado", pvp=Decimal("2.00"), iva_tarifa=Decimal("0.00"), stock_actual=0, activo=True),
        ]

    def descontar_stock(self, session, id_producto, cantidad, id_usuario, motivo):
        product = session.get(ProductoFixture, id_producto)
        product.stock_actual -= cantidad
        if self.falla:
            raise RuntimeError("fallo kardex simulado")


def test_calculo_tasas_y_round_half_up(db):
    service = VentasService(db)
    result = service.calcular_carrito([
        {"id_producto": 1, "cantidad": 3, "precio_unit": Decimal("0.335"), "tarifa_iva": Decimal("15.00")},
        {"id_producto": 2, "cantidad": 2, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("0.00")},
    ])
    assert result["subtotal"] == Decimal("21.02")
    assert result["base_iva_15"] == Decimal("1.02")
    assert result["base_iva_0"] == Decimal("20.00")
    assert result["iva_total"] == Decimal("0.15")
    assert result["total"] == Decimal("21.17")
    descuento = VentasService(db).calcular_carrito([{"id_producto": 1, "cantidad": 1, "precio_unit": Decimal("100.00"), "tarifa_iva": Decimal("15.00"), "descuento": {"tipo": "porcentaje", "valor": Decimal("10")}}], {"tipo": "valor", "valor": Decimal("5.00")})
    assert descuento["lineas"][0]["descuento"] == Decimal("15.00")
    assert descuento["base_iva_15"] == Decimal("85.00")
    assert descuento["total"] == Decimal("97.75")


def test_busqueda_producto_solo_activos_con_stock_y_nombre_parcial():
    result = buscar_producto(nombre="leche", inventario=FakeInventario(), _=CurrentUser(1, "cajero", "Cajero", "jti"))
    assert len(result.data) == 1
    assert result.data[0].sku == "SKU1"


def test_descuento_exactamente_15_y_mas_de_15_requiere_admin(db):
    service = VentasService(db)
    assert service._monto_descuento(Decimal("100.00"), {"tipo": "porcentaje", "valor": Decimal("15")}) == Decimal("15.00")
    with pytest.raises(ForbiddenException):
        service._autorizar_descuento({"tipo": "porcentaje", "valor": Decimal("15.01"), "username_admin": "no", "password_admin": "x"})
    admin_role = Rol(nombre="Administrador", permisos_json={}, activo=True)
    db.add(admin_role)
    db.flush()
    db.add(Usuario(id_rol=admin_role.id_rol, cedula="1710034066", nombres_completos="Admin", username="admin4", password_hash=hash_password("Secreto123"), estado=True, bloqueado=False))
    db.commit()
    assert service._autorizar_descuento({"tipo": "porcentaje", "valor": Decimal("15.01"), "username_admin": "admin4", "password_admin": "Secreto123"}) is not None
    with pytest.raises(ForbiddenException):
        service._autorizar_descuento({"tipo": "porcentaje", "valor": Decimal("15.01"), "username_admin": "admin4", "password_admin": "incorrecta"})
    with pytest.raises(ForbiddenException):
        service._autorizar_descuento({"tipo": "valor", "valor": Decimal("16.00")}, Decimal("100.00"))
    assert service._autorizar_descuento({"tipo": "valor", "valor": Decimal("16.00"), "username_admin": "admin4", "password_admin": "Secreto123"}, Decimal("100.00")) is not None


def test_promocion_vigente_y_vencida_no_se_aplica(db):
    service = VentasService(db)
    vigente = Promocion(id_promocion=2, nombre="Hoy", tipo="porcentaje", valor=Decimal("10"), alcance="producto", id_producto=1, fecha_inicio=date.today(), fecha_fin=date.today(), activa=True)
    vencida = Promocion(id_promocion=1, nombre="Antes", tipo="valor", valor=Decimal("9"), alcance="producto", id_producto=1, fecha_inicio=date(2020, 1, 1), fecha_fin=date(2020, 1, 2), activa=True)
    line = {"id_producto": 1, "cantidad": 1, "precio_unit": Decimal("100.00")}
    assert service.aplicar_promocion(line, [vencida, vigente])["descuento"] == Decimal("10.00")
    assert "descuento" not in service.aplicar_promocion(line, [vencida], hoy=date.today())


def test_anular_item_en_proceso_registra_auditoria(db):
    resultado = VentasService(db).anular_item_en_proceso(5, 8, 2)
    assert resultado["estado"] == "ANULADO"
    assert db.scalar(select(AuditoriaLog)).accion == "ANULAR_ITEM_CARRITO"


def test_crear_promocion_pasa_por_service_y_repository(db):
    request = PromocionRequest(
        nombre="Descuento día",
        tipo="porcentaje",
        valor=Decimal("10"),
        alcance="producto",
        id_producto=1,
        fecha_inicio=date.today(),
        fecha_fin=date.today(),
        activa=True,
    )
    promo = PromocionService(db).crear(request, 9)
    assert promo.id_promocion is not None
    assert db.scalar(select(AuditoriaLog).where(AuditoriaLog.accion == "CREAR_PROMOCION")) is not None


def test_confirmacion_revierte_venta_secuencial_y_stock_si_falla(db):
    inventory = FakeInventario(db, falla=True)
    service = VentasService(db, inventory, FakeCaja())
    with pytest.raises(RuntimeError):
        service.confirmar_venta(9, [{"id_producto": 1, "cantidad": 2, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}], 1)
    assert db.scalar(select(Venta)) is None
    assert db.scalar(select(ConfiguracionGeneral)).secuencial_venta == 1
    assert db.get(ProductoFixture, 1).stock_actual == 5


def test_confirmacion_completa_secuencial_y_detalles(db):
    service = VentasService(db, FakeInventario(db), FakeCaja())
    venta = service.confirmar_venta(9, [{"id_producto": 1, "cantidad": 2, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}], 1)
    assert venta.num_ticket == "001-001-000000001"
    assert venta.total == Decimal("23.00")
    assert db.scalar(select(ConfiguracionGeneral)).secuencial_venta == 2
    assert db.get(ProductoFixture, 1).stock_actual == 3
    consultada = VentaService(db).obtener_por_id(venta.id_venta)
    assert consultada.id_turno == 7
    assert isinstance(consultada.total, Decimal)
    assert db.scalar(select(DetalleVenta).where(DetalleVenta.id_venta == venta.id_venta)).cantidad == 2


def test_mapeo_venta_detalle_coincide_schema_y_fk_producto_fixture():
    assert {"id_venta", "id_turno", "id_cliente", "id_usuario", "id_autorizador", "num_ticket", "subtotal", "descuento", "iva_total", "base_iva_15", "base_iva_0", "total", "estado", "fecha_hora"} == set(Venta.__table__.columns.keys())
    assert {"id_detalle", "id_venta", "id_producto", "cantidad", "precio_unit", "tarifa_iva", "descuento", "base_imponible", "iva", "id_promocion", "nombre_producto", "sku_producto", "codigo_barras"} == set(DetalleVenta.__table__.columns.keys())
    assert {fk.target_fullname for fk in Venta.__table__.foreign_keys} == {"cajas_turno.id_turno", "clientes.id_cliente", "usuarios.id_usuario"}
    expected_fks = {"ventas.id_venta"}
    actual_fks = {fk.target_fullname for fk in DetalleVenta.__table__.foreign_keys}
    assert actual_fks == expected_fks | {"productos.id_producto", "promociones.id_promocion"}


def test_obtener_por_id_venta_inexistente_lanza_not_found(db):
    with pytest.raises(ResourceNotFoundException):
        VentaService(db).obtener_por_id(999)


def test_confirmar_sin_id_cliente_usa_consumidor_final_y_turno_persona5(db):
    request = ConfirmarVentaRequest(
        lineas=[{"id_producto": 1, "cantidad": 1, "precio_unit": "10.00", "tarifa_iva": "15.00"}]
    )
    venta = VentaService(db, inventario=FakeInventario(db)).confirmar_venta(9, request)
    assert venta.id_turno == 7
    assert venta.id_cliente == 1


def test_promocion_vigente_del_admin_mayor_a_15_se_aplica_sin_otra_autorizacion(db):
    db.add(Promocion(nombre="Oferta 20", tipo="porcentaje", valor=Decimal("20"), alcance="producto", id_producto=1,
                     fecha_inicio=date.today(), fecha_fin=date.today(), activa=True))
    db.commit()
    result = VentasService(db).calcular_carrito([{"id_producto": 1, "cantidad": 1, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}])
    assert result["lineas"][0]["descuento"] == Decimal("2.00")
    assert result["base_iva_15"] == Decimal("8.00")
    assert result["iva_total"] == Decimal("1.20")
    assert result["total"] == Decimal("9.20")


def test_calculo_carrito_no_permite_superar_stock(db):
    service = VentasService(db, inventario=FakeInventario(db))
    with pytest.raises(BusinessException):
        service.calcular_carrito([{"id_producto": 1, "cantidad": 6, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}])


def test_pago_se_confirma_en_la_misma_transaccion_y_ticket_guarda_snapshot(db):
    service = VentasService(db, InventarioPortAdapter(db), CajaPortAdapter(db), pago=PagoPortAdapter(db))
    venta = service.confirmar_venta(9, [{"id_producto": 1, "cantidad": 2, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}], 1,
                                    pagos=[{"medio_pago": "EFECTIVO", "monto": Decimal("24.00")}])
    comprobante = service.comprobante(venta.id_venta, PagoPortAdapter(db).obtener_pagos_de_venta(venta.id_venta))
    assert comprobante["lineas"][0]["nombre"] == "Producto"
    assert comprobante["lineas"][0]["sku"] == "SKU1"
    assert comprobante["base_iva_15"] == "20.00"
    assert comprobante["iva"] == "3.00"
    assert comprobante["total"] == "23.00"
    assert comprobante["total_recibido"] == "24.00"
    assert comprobante["vuelto"] == "1.00"
    assert db.get(CajaTurno, 7).saldo_esperado == Decimal("43.00")
    assert db.scalar(select(MovimientoKardex).where(MovimientoKardex.tipo == "SALIDA_VENTA")).saldo_resultante == 3


def test_pago_insuficiente_revierte_venta_pago_secuencial_y_stock(db):
    service = VentasService(db, InventarioPortAdapter(db), CajaPortAdapter(db), pago=PagoPortAdapter(db))
    with pytest.raises(BusinessException):
        service.confirmar_venta(9, [{"id_producto": 1, "cantidad": 2, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}], 1,
                                pagos=[{"medio_pago": "EFECTIVO", "monto": Decimal("22.00")}])
    assert db.scalar(select(Venta)) is None
    assert db.scalar(select(ConfiguracionGeneral)).secuencial_venta == 1
    assert db.get(ProductoFixture, 1).stock_actual == 5
    assert db.scalar(select(MovimientoKardex)) is None
    assert not db.scalar(select(AuditoriaLog).where(AuditoriaLog.accion == "CONFIRMAR_VENTA"))


def test_fallo_despues_de_kardex_revierte_toda_la_venta_con_adaptador_real(db):
    class InventarioFallaTrasKardex(InventarioPortAdapter):
        def descontar_stock(self, session, id_producto, cantidad, id_usuario, motivo):
            super().descontar_stock(session, id_producto, cantidad, id_usuario, motivo)
            raise RuntimeError("fallo posterior al Kardex")

    service = VentasService(db, InventarioFallaTrasKardex(db), CajaPortAdapter(db))
    with pytest.raises(RuntimeError):
        service.confirmar_venta(9, [{"id_producto": 1, "cantidad": 2, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}], 1)
    assert db.scalar(select(Venta)) is None
    assert db.scalar(select(MovimientoKardex)) is None
    assert db.get(ProductoFixture, 1).stock_actual == 5
    assert db.scalar(select(ConfiguracionGeneral)).secuencial_venta == 1


def test_endpoint_busqueda_y_permisos_integrados_con_testclient(db):
    def db_override():
        yield db

    app.dependency_overrides[get_db] = db_override
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(9, "cajero-test", "Cajero", "jti")
    client = TestClient(app)
    try:
        response = client.get("/api/ventas/productos/buscar", params={"nombre": "Producto"})
        assert response.status_code == 200
        assert response.json()["data"][0]["sku"] == "SKU1"
        calculated = client.post("/api/ventas/carrito/calcular", json={"lineas": [{"id_producto": 1, "cantidad": 1, "precio_unit": "10.00", "tarifa_iva": "15.00"}]})
        assert calculated.status_code == 200
        assert calculated.json()["data"][0]["total"] == "11.50" or calculated.json()["data"][0]["total"] == 11.5
        db.get(CajaTurno, 7).estado = "CERRADA"
        db.commit()
        no_turno = client.post("/api/ventas/confirmar", json={"lineas": [{"id_producto": 1, "cantidad": 1, "precio_unit": "10.00", "tarifa_iva": "15.00"}]})
        assert no_turno.status_code == 400
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(10, "bodeguero-test", "Bodeguero", "jti")
        forbidden = client.get("/api/ventas/productos/buscar", params={"nombre": "Producto"})
        assert forbidden.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_endpoints_promociones_admin_vigencia_y_validacion(db):
    def db_override():
        yield db

    app.dependency_overrides[get_db] = db_override
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(9, "admin-test", "Administrador", "jti")
    client = TestClient(app)
    payload = {
        "nombre": "Oferta de prueba",
        "tipo": "porcentaje",
        "valor": "10.00",
        "alcance": "producto",
        "id_producto": 1,
        "fecha_inicio": date.today().isoformat(),
        "fecha_fin": date.today().isoformat(),
        "activa": True,
    }
    try:
        creada = client.post("/api/promociones", json=payload)
        assert creada.status_code == 200
        assert creada.json()["data"][0]["nombre"] == "Oferta de prueba"

        vigentes = client.get("/api/promociones/vigentes")
        assert vigentes.status_code == 200
        assert any(promo["id_promocion"] == creada.json()["data"][0]["id_promocion"] for promo in vigentes.json()["data"])

        invalida = {**payload, "fecha_fin": "2020-01-01", "fecha_inicio": "2020-01-02"}
        assert client.post("/api/promociones", json=invalida).status_code == 400

        app.dependency_overrides[get_current_user] = lambda: CurrentUser(9, "cajero-test", "Cajero", "jti")
        prohibida = client.post("/api/promociones", json=payload)
        assert prohibida.status_code == 403
    finally:
        app.dependency_overrides.clear()
