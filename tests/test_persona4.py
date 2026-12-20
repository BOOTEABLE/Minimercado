from datetime import date
from decimal import Decimal
from types import SimpleNamespace
import pytest
from sqlalchemy import Boolean, Column, Integer, Numeric, String, create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.config.database import Base as ORMBase
from app.models.configuracion_general import ConfiguracionGeneral
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.models.promocion import Promocion
from app.models.venta import Venta
from app.models.auditoria_log import AuditoriaLog
from app.config.security import hash_password
from app.exceptions.app_exceptions import ForbiddenException
from app.controllers.ventas_controller import buscar_producto
from app.config.security import CurrentUser


class ProductoFixture(ORMBase):
    __tablename__ = "productos"
    id_producto = Column(Integer, primary_key=True)
    codigo_barras = Column(String(13))
    sku = Column(String(30))
    nombre = Column(String(100))
    pvp = Column(Numeric(10, 2))
    iva_tarifa = Column(Numeric(5, 2))
    stock_actual = Column(Integer)
    activo = Column(Boolean)
from app.services.ventas.ventas_service import VentasService


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    ORMBase.metadata.create_all(engine)
    session = Session(engine)
    session.add(ConfiguracionGeneral(razon_social="Tienda", nombre_comercial="Tienda", ruc="1790016919001", direccion="Centro", telefono="099", iva_tarifa_general=Decimal("15.00"), iva_tarifa_cero=Decimal("0.00"), secuencial_venta=1))
    session.add(ProductoFixture(id_producto=1, codigo_barras="123", sku="SKU1", nombre="Producto", pvp=Decimal("10.00"), iva_tarifa=Decimal("15.00"), stock_actual=5, activo=True))
    session.commit()
    yield session
    session.close()
    ORMBase.metadata.drop_all(engine)


class FakeCaja:
    def obtener_turno_abierto(self, id_usuario):
        return SimpleNamespace(id_turno=7)


class FakeInventario:
    def __init__(self, falla=False):
        self.falla = falla

    def obtener_producto(self, id_producto):
        return db_session.get(ProductoFixture, id_producto)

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
    db.add(Usuario(id_rol=admin_role.id_rol, cedula="1710034065", nombres_completos="Admin", username="admin4", password_hash=hash_password("Secreto123"), estado=True, bloqueado=False))
    db.commit()
    assert service._autorizar_descuento({"tipo": "porcentaje", "valor": Decimal("15.01"), "username_admin": "admin4", "password_admin": "Secreto123"}) is not None
    with pytest.raises(ForbiddenException):
        service._autorizar_descuento({"tipo": "porcentaje", "valor": Decimal("15.01"), "username_admin": "admin4", "password_admin": "incorrecta"})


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


def test_confirmacion_revierte_venta_secuencial_y_stock_si_falla(db):
    global db_session
    db_session = db
    inventory = FakeInventario(falla=True)
    service = VentasService(db, inventory, FakeCaja())
    with pytest.raises(RuntimeError):
        service.confirmar_venta(9, [{"id_producto": 1, "cantidad": 2, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}], 1)
    assert db.scalar(select(Venta)) is None
    assert db.scalar(select(ConfiguracionGeneral)).secuencial_venta == 1
    assert db.get(ProductoFixture, 1).stock_actual == 5


def test_confirmacion_completa_secuencial_y_detalles(db):
    global db_session
    db_session = db
    service = VentasService(db, FakeInventario(), FakeCaja())
    venta = service.confirmar_venta(9, [{"id_producto": 1, "cantidad": 2, "precio_unit": Decimal("10.00"), "tarifa_iva": Decimal("15.00")}], 1)
    assert venta.num_ticket == "001-001-000000001"
    assert venta.total == Decimal("23.00")
    assert db.scalar(select(ConfiguracionGeneral)).secuencial_venta == 2
    assert db.get(ProductoFixture, 1).stock_actual == 3
