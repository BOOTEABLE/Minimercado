"""Pruebas unitarias aisladas (sin BD real) para los 4 servicios de Persona 3 (T02.04).

Servicios cubiertos:
- ProveedorService
- ProveedorProductoService
- OrdenCompraService
- RecepcionCompraService
"""

from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.movimiento_kardex import MovimientoKardex
from app.models.orden_compra import (
    ESTADO_OC_ANULADA,
    ESTADO_OC_ENVIADA,
    ESTADO_OC_PENDIENTE,
    ESTADO_OC_RECIBIDA_PARCIAL,
    ESTADO_OC_RECIBIDA_TOTAL,
    ESTADOS_ORDEN_COMPRA,
)
from app.models.proveedor import Proveedor
from app.models.proveedor_producto import HistorialCostoProveedor
from app.models.recepcion_compra import (
    DISCREPANCIA_DANADO,
    DISCREPANCIA_FALTANTE,
    DISCREPANCIA_SOBRANTE,
    RecepcionCompra,
)
from app.schemas.orden_compra_schema import (
    DetalleOrdenCompraRequest,
    OrdenCompraCreateRequest,
    OrdenCompraEstadoRequest,
)
from app.schemas.proveedor_producto_schema import (
    ProveedorProductoRequest,
    ProveedorProductoUpdateRequest,
)
from app.schemas.proveedor_schema import ProveedorRequest, ProveedorUpdateRequest
from app.schemas.recepcion_compra_schema import (
    DetalleRecepcionRequest,
    RecepcionCompraCreateRequest,
)
from app.services.orden_compra_service import OrdenCompraService
from app.services.proveedor_producto_service import ProveedorProductoService
from app.services.proveedor_service import ProveedorService
from app.services.recepcion_compra_service import RecepcionCompraService


# ---------------------------------------------------------------------------
# Helpers de construcción de entidades falsas en memoria
# ---------------------------------------------------------------------------

def _make_proveedor(
    id_proveedor: int = 1,
    ruc: str = "1790016919001",
    razon_social: str = "Distribuidora Alimentos Ecuador S.A.",
    condicion_pago: str = "Crédito 30 días",
    activo: bool = True,
) -> SimpleNamespace:
    return SimpleNamespace(
        id_proveedor=id_proveedor,
        ruc=ruc,
        razon_social=razon_social,
        condicion_pago=condicion_pago,
        activo=activo,
    )


def _make_producto(
    id_producto: int = 10,
    sku: str = "SKU-001",
    nombre: str = "Aceite Vegetal 1L",
    precio_costo: Decimal = Decimal("2.00"),
    iva_tarifa: Decimal = Decimal("15.00"),
    stock_actual: int = 10,
    activo: bool = True,
) -> SimpleNamespace:
    return SimpleNamespace(
        id_producto=id_producto,
        sku=sku,
        nombre=nombre,
        precio_costo=precio_costo,
        iva_tarifa=iva_tarifa,
        stock_actual=stock_actual,
        activo=activo,
    )


def _make_config(
    iva_tarifa_general: Decimal = Decimal("15.00"),
    iva_tarifa_cero: Decimal = Decimal("0.00"),
) -> SimpleNamespace:
    return SimpleNamespace(
        iva_tarifa_general=iva_tarifa_general,
        iva_tarifa_cero=iva_tarifa_cero,
    )


# ---------------------------------------------------------------------------
# 1. ProveedorService
# ---------------------------------------------------------------------------

class TestProveedorService:
    @pytest.fixture
    def ctx(self):
        db = MagicMock()
        with (
            patch("app.services.proveedor_service.ProveedorRepository") as repo_cls,
            patch("app.services.proveedor_service.AuditoriaService") as audit_cls,
        ):
            repo = repo_cls.return_value
            audit = audit_cls.return_value
            service = ProveedorService(db)
            yield SimpleNamespace(db=db, repo=repo, audit=audit, service=service)

    def test_listar_delega_filtros_busqueda_y_activos(self, ctx):
        esperados = [_make_proveedor(id_proveedor=1), _make_proveedor(id_proveedor=2)]
        ctx.repo.find_all.return_value = esperados

        resultado = ctx.service.listar(solo_activos=True, buscar="Alimentos")

        assert resultado == esperados
        ctx.repo.find_all.assert_called_once_with(solo_activos=True, buscar="Alimentos")

    def test_obtener_por_id_existente(self, ctx):
        prov = _make_proveedor(id_proveedor=7, razon_social="Proveedor Siete")
        ctx.repo.find_by_id.return_value = prov

        resultado = ctx.service.obtener_por_id(7)

        assert resultado is prov
        assert resultado.razon_social == "Proveedor Siete"
        ctx.repo.find_by_id.assert_called_once_with(7)

    def test_obtener_por_id_inexistente_lanza_not_found(self, ctx):
        ctx.repo.find_by_id.return_value = None

        with pytest.raises(ResourceNotFoundException) as exc_info:
            ctx.service.obtener_por_id(999)

        assert exc_info.value.campo == "id_proveedor"
        assert "999" in str(exc_info.value)

    def test_crear_proveedor_valido_normaliza_y_audita(self, ctx):
        ctx.repo.find_by_ruc.return_value = None

        def _fake_save(p: Proveedor) -> Proveedor:
            p.id_proveedor = 42
            return p

        ctx.repo.save.side_effect = _fake_save
        req = ProveedorRequest(
            ruc="1790016919001",
            razon_social="  Distribuidora Andes S.A.  ",
            condicion_pago="  Crédito 30 días  ",
            activo=True,
        )

        creado = ctx.service.crear(req, id_usuario_actor=5)

        assert creado.id_proveedor == 42
        assert creado.ruc == "1790016919001"
        assert creado.razon_social == "Distribuidora Andes S.A."
        assert creado.condicion_pago == "Crédito 30 días"
        assert creado.activo is True
        ctx.repo.find_by_ruc.assert_called_once_with("1790016919001")
        ctx.repo.save.assert_called_once()
        ctx.audit.registrar_evento.assert_called_once()
        args = ctx.audit.registrar_evento.call_args.args
        assert args[0] == 5
        assert args[1] == "PROVEEDORES"
        assert args[2] == "CREAR_PROVEEDOR"

    @pytest.mark.parametrize("ruc_invalido", ["1790016918001", "1790016919000", "9999999999001"])
    def test_crear_proveedor_ruc_invalido(self, ctx, ruc_invalido):
        ctx.repo.find_by_ruc.return_value = None
        req = ProveedorRequest(
            ruc=ruc_invalido,
            razon_social="Proveedor Inválido",
            condicion_pago="Contado",
        )

        with pytest.raises(BusinessException) as exc_info:
            ctx.service.crear(req, id_usuario_actor=1)

        assert exc_info.value.campo == "ruc"
        assert "13 dígitos" in str(exc_info.value)
        ctx.repo.find_by_ruc.assert_not_called()
        ctx.repo.save.assert_not_called()
        ctx.audit.registrar_evento.assert_not_called()

    def test_crear_proveedor_ruc_duplicado(self, ctx):
        ctx.repo.find_by_ruc.return_value = _make_proveedor(id_proveedor=1, ruc="1790016919001")
        req = ProveedorRequest(
            ruc="1790016919001",
            razon_social="Duplicado S.A.",
            condicion_pago="Contado",
        )

        with pytest.raises(BusinessException) as exc_info:
            ctx.service.crear(req, id_usuario_actor=1)

        assert exc_info.value.campo == "ruc"
        assert "1790016919001" in str(exc_info.value)
        ctx.repo.save.assert_not_called()
        ctx.audit.registrar_evento.assert_not_called()

    def test_actualizar_proveedor_valido_mismo_ruc(self, ctx):
        existente = _make_proveedor(id_proveedor=3, ruc="1790016919001", razon_social="Vieja S.A.")
        ctx.repo.find_by_id.return_value = existente
        ctx.repo.find_by_ruc.return_value = existente
        ctx.repo.save.side_effect = lambda p: p
        req = ProveedorUpdateRequest(
            ruc="1790016919001",
            razon_social="  Nueva S.A.  ",
            condicion_pago="  Contado  ",
            activo=True,
        )

        actualizado = ctx.service.actualizar(3, req, id_usuario_actor=2)

        assert actualizado.ruc == "1790016919001"
        assert actualizado.razon_social == "Nueva S.A."
        assert actualizado.condicion_pago == "Contado"
        assert actualizado.activo is True
        ctx.repo.save.assert_called_once_with(existente)
        ctx.audit.registrar_evento.assert_called_once()
        assert ctx.audit.registrar_evento.call_args.args[2] == "MODIFICAR_PROVEEDOR"

    def test_actualizar_proveedor_ruc_invalido(self, ctx):
        ctx.repo.find_by_id.return_value = _make_proveedor(id_proveedor=3)
        req = ProveedorUpdateRequest(
            ruc="1790016918001",
            razon_social="Actualizado",
            condicion_pago="Contado",
        )

        with pytest.raises(BusinessException) as exc_info:
            ctx.service.actualizar(3, req, id_usuario_actor=2)

        assert exc_info.value.campo == "ruc"
        ctx.repo.save.assert_not_called()

    def test_actualizar_proveedor_ruc_duplicado_en_otro_id(self, ctx):
        ctx.repo.find_by_id.return_value = _make_proveedor(id_proveedor=3, ruc="1710034065001")
        ctx.repo.find_by_ruc.return_value = _make_proveedor(id_proveedor=99, ruc="1790016919001")
        req = ProveedorUpdateRequest(
            ruc="1790016919001",
            razon_social="Intento Duplicado",
            condicion_pago="Contado",
        )

        with pytest.raises(BusinessException) as exc_info:
            ctx.service.actualizar(3, req, id_usuario_actor=2)

        assert exc_info.value.campo == "ruc"
        assert "otro proveedor" in str(exc_info.value)
        ctx.repo.save.assert_not_called()
        ctx.audit.registrar_evento.assert_not_called()

    def test_actualizar_proveedor_inexistente(self, ctx):
        ctx.repo.find_by_id.return_value = None
        req = ProveedorUpdateRequest(
            ruc="1790016919001",
            razon_social="No Existe",
            condicion_pago="Contado",
        )

        with pytest.raises(ResourceNotFoundException) as exc_info:
            ctx.service.actualizar(404, req, id_usuario_actor=1)

        assert exc_info.value.campo == "id_proveedor"

    def test_inactivar_proveedor_logica(self, ctx):
        prov = _make_proveedor(id_proveedor=8, activo=True)
        ctx.repo.find_by_id.return_value = prov
        ctx.repo.save.side_effect = lambda p: p

        res = ctx.service.inactivar(8, id_usuario_actor=4)

        assert res.activo is False
        ctx.repo.save.assert_called_once_with(prov)
        ctx.audit.registrar_evento.assert_called_once()
        args = ctx.audit.registrar_evento.call_args.args
        assert args[2] == "INACTIVAR_PROVEEDOR"
        assert "Inactivo" in args[3]

    def test_activar_proveedor_registra_auditoria(self, ctx):
        prov = _make_proveedor(id_proveedor=8, activo=False)
        ctx.repo.find_by_id.return_value = prov
        ctx.repo.save.side_effect = lambda p: p

        res = ctx.service.cambiar_estado(8, True, id_usuario_actor=4)

        assert res.activo is True
        ctx.repo.save.assert_called_once_with(prov)
        args = ctx.audit.registrar_evento.call_args.args
        assert args[2] == "ACTIVAR_PROVEEDOR"
        assert "Activo" in args[3]


# ---------------------------------------------------------------------------
# 2. ProveedorProductoService
# ---------------------------------------------------------------------------

class TestProveedorProductoService:
    @pytest.fixture
    def ctx(self):
        db = MagicMock()
        with (
            patch("app.services.proveedor_producto_service.ProveedorProductoRepository") as repo_cls,
            patch("app.services.proveedor_producto_service.ProveedorRepository") as prov_repo_cls,
            patch("app.services.proveedor_producto_service.AuditoriaService") as audit_cls,
        ):
            repo = repo_cls.return_value
            prov_repo = prov_repo_cls.return_value
            audit = audit_cls.return_value
            service = ProveedorProductoService(db)
            yield SimpleNamespace(
                db=db, repo=repo, prov_repo=prov_repo, audit=audit, service=service
            )

    def test_listar_por_proveedor_convierte_a_response(self, ctx):
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1)
        prod = _make_producto(id_producto=10, sku="SKU-ARR", nombre="Arroz 1kg")
        ahora = datetime(2026, 6, 1, 10, 0, 0)
        asoc1 = SimpleNamespace(
            id_proveedor_producto=1,
            id_proveedor=1,
            id_producto=10,
            producto=prod,
            costo_referencia=Decimal("1.5"),
            plazo_entrega_dias=3,
            activo=True,
            actualizado_en=ahora,
        )
        asoc2 = SimpleNamespace(
            id_proveedor_producto=2,
            id_proveedor=1,
            id_producto=11,
            producto=None,
            costo_referencia=Decimal("2.00"),
            plazo_entrega_dias=5,
            activo=False,
            actualizado_en=ahora,
        )
        ctx.repo.find_by_proveedor.return_value = [asoc1, asoc2]

        res = ctx.service.listar_por_proveedor(1, solo_activos=True)

        assert len(res) == 2
        assert res[0].producto_sku == "SKU-ARR"
        assert res[0].costo_referencia == Decimal("1.50")
        assert res[1].producto_sku is None
        assert res[1].producto_nombre is None
        ctx.repo.find_by_proveedor.assert_called_once_with(1, solo_activos=True)

    def test_asociar_valida_registra_historial_y_auditoria(self, ctx):
        prov = _make_proveedor(id_proveedor=1, activo=True)
        prod = _make_producto(id_producto=10, sku="SKU-ARR", nombre="Arroz 1kg")
        ctx.prov_repo.find_by_id.return_value = prov
        ctx.repo.find_producto_by_id.return_value = prod
        ctx.repo.find_asociacion.return_value = None

        def _fake_save(asoc):
            asoc.id_proveedor_producto = 55
            asoc.producto = prod
            return asoc

        ctx.repo.save.side_effect = _fake_save
        req = ProveedorProductoRequest(
            id_producto=10,
            costo_referencia=Decimal("1.1"),
            plazo_entrega_dias=4,
            activo=True,
        )

        res = ctx.service.asociar(1, req, id_usuario_actor=9)

        assert res.id_proveedor_producto == 55
        assert res.costo_referencia == Decimal("1.10")
        assert res.plazo_entrega_dias == 4
        assert res.producto_sku == "SKU-ARR"
        ctx.repo.save.assert_called_once()
        ctx.repo.save_historial.assert_called_once()
        hist = ctx.repo.save_historial.call_args.args[0]
        assert isinstance(hist, HistorialCostoProveedor)
        assert hist.costo_unitario == Decimal("1.10")
        assert hist.id_usuario == 9
        assert hist.observacion == "Costo inicial de asociación"
        ctx.audit.registrar_evento.assert_called_once()
        assert ctx.audit.registrar_evento.call_args.args[2] == "ASOCIAR_PRODUCTO_PROVEEDOR"

    def test_asociar_proveedor_inexistente(self, ctx):
        ctx.prov_repo.find_by_id.return_value = None
        req = ProveedorProductoRequest(
            id_producto=10, costo_referencia=Decimal("1.10"), plazo_entrega_dias=2
        )

        with pytest.raises(ResourceNotFoundException) as exc_info:
            ctx.service.asociar(99, req, id_usuario_actor=1)

        assert exc_info.value.campo == "id_proveedor"
        ctx.repo.save.assert_not_called()
        ctx.repo.save_historial.assert_not_called()

    def test_asociar_proveedor_inactivo(self, ctx):
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1, activo=False)
        req = ProveedorProductoRequest(
            id_producto=10, costo_referencia=Decimal("1.10"), plazo_entrega_dias=2
        )

        with pytest.raises(BusinessException) as exc_info:
            ctx.service.asociar(1, req, id_usuario_actor=1)

        assert exc_info.value.campo == "id_proveedor"
        assert "inactivo" in str(exc_info.value)
        ctx.repo.save.assert_not_called()

    def test_asociar_producto_inexistente(self, ctx):
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1, activo=True)
        ctx.repo.find_producto_by_id.return_value = None
        req = ProveedorProductoRequest(
            id_producto=777, costo_referencia=Decimal("1.10"), plazo_entrega_dias=2
        )

        with pytest.raises(ResourceNotFoundException) as exc_info:
            ctx.service.asociar(1, req, id_usuario_actor=1)

        assert exc_info.value.campo == "id_producto"
        ctx.repo.save.assert_not_called()
        ctx.repo.save_historial.assert_not_called()

    def test_asociar_duplicada_lanza_business_exception(self, ctx):
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1, activo=True)
        ctx.repo.find_producto_by_id.return_value = _make_producto(id_producto=10, nombre="Arroz")
        ctx.repo.find_asociacion.return_value = SimpleNamespace(id_proveedor_producto=1)
        req = ProveedorProductoRequest(
            id_producto=10, costo_referencia=Decimal("1.20"), plazo_entrega_dias=2
        )

        with pytest.raises(BusinessException) as exc_info:
            ctx.service.asociar(1, req, id_usuario_actor=1)

        assert exc_info.value.campo == "id_producto"
        assert "ya está asociado" in str(exc_info.value)
        ctx.repo.save.assert_not_called()
        ctx.repo.save_historial.assert_not_called()

    def test_actualizar_cambio_costo_agrega_registro_historico(self, ctx):
        prov = _make_proveedor(id_proveedor=1)
        prod = _make_producto(id_producto=10, sku="SKU-ARR", nombre="Arroz 1kg")
        asoc = SimpleNamespace(
            id_proveedor_producto=55,
            id_proveedor=1,
            id_producto=10,
            producto=prod,
            costo_referencia=Decimal("1.10"),
            plazo_entrega_dias=4,
            activo=True,
            actualizado_en=datetime(2026, 1, 1),
        )
        ctx.prov_repo.find_by_id.return_value = prov
        ctx.repo.find_producto_by_id.return_value = prod
        ctx.repo.find_asociacion.return_value = asoc
        ctx.repo.save.side_effect = lambda a: a
        req = ProveedorProductoUpdateRequest(
            costo_referencia=Decimal("1.35"),
            plazo_entrega_dias=6,
            activo=True,
        )

        res = ctx.service.actualizar(1, 10, req, id_usuario_actor=3)

        assert res.costo_referencia == Decimal("1.35")
        assert res.plazo_entrega_dias == 6
        ctx.repo.save.assert_called_once_with(asoc)
        ctx.repo.save_historial.assert_called_once()
        hist = ctx.repo.save_historial.call_args.args[0]
        assert hist.costo_unitario == Decimal("1.35")
        assert hist.observacion == "Actualización de costo (1.10 -> 1.35)"
        ctx.audit.registrar_evento.assert_called_once()
        assert ctx.audit.registrar_evento.call_args.args[2] == "ACTUALIZAR_PRODUCTO_PROVEEDOR"

    def test_actualizar_mismo_costo_no_agrega_historial(self, ctx):
        prod = _make_producto(id_producto=10)
        asoc = SimpleNamespace(
            id_proveedor_producto=55,
            id_proveedor=1,
            id_producto=10,
            producto=prod,
            costo_referencia=Decimal("1.35"),
            plazo_entrega_dias=6,
            activo=True,
            actualizado_en=datetime(2026, 1, 1),
        )
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1)
        ctx.repo.find_producto_by_id.return_value = prod
        ctx.repo.find_asociacion.return_value = asoc
        ctx.repo.save.side_effect = lambda a: a
        req = ProveedorProductoUpdateRequest(
            costo_referencia=Decimal("1.35"),
            plazo_entrega_dias=3,
            activo=True,
        )

        res = ctx.service.actualizar(1, 10, req, id_usuario_actor=3)

        assert res.plazo_entrega_dias == 3
        ctx.repo.save.assert_called_once_with(asoc)
        ctx.repo.save_historial.assert_not_called()
        ctx.audit.registrar_evento.assert_called_once()

    def test_actualizar_asociacion_inexistente(self, ctx):
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1)
        ctx.repo.find_producto_by_id.return_value = _make_producto(id_producto=10)
        ctx.repo.find_asociacion.return_value = None
        req = ProveedorProductoUpdateRequest(
            costo_referencia=Decimal("1.50"), plazo_entrega_dias=2
        )

        with pytest.raises(ResourceNotFoundException) as exc_info:
            ctx.service.actualizar(1, 10, req, id_usuario_actor=1)

        assert exc_info.value.campo == "id_producto"
        ctx.repo.save.assert_not_called()

    def test_consultar_historial_costos_y_por_producto(self, ctx):
        desde = datetime(2026, 1, 1)
        hasta = datetime(2026, 12, 31)
        registros = [SimpleNamespace(costo_unitario=Decimal("1.10"))]
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1)
        ctx.repo.find_producto_by_id.return_value = _make_producto(id_producto=10)
        ctx.repo.find_historial.return_value = registros

        r1 = ctx.service.consultar_historial_costos(1, 10, desde=desde, hasta=hasta)
        r2 = ctx.service.consultar_historial_por_producto(10, id_proveedor=None, desde=desde, hasta=hasta)

        assert r1 == registros
        assert r2 == registros
        assert ctx.repo.find_historial.call_count == 2
        ctx.repo.find_historial.assert_any_call(
            id_producto=10, id_proveedor=1, desde=desde, hasta=hasta
        )
        ctx.repo.find_historial.assert_any_call(
            id_producto=10, id_proveedor=None, desde=desde, hasta=hasta
        )


# ---------------------------------------------------------------------------
# 3. OrdenCompraService
# ---------------------------------------------------------------------------

class TestOrdenCompraService:
    @pytest.fixture
    def ctx(self):
        db = MagicMock()
        with (
            patch("app.services.orden_compra_service.OrdenCompraRepository") as repo_cls,
            patch("app.services.orden_compra_service.ProveedorRepository") as prov_repo_cls,
            patch("app.services.orden_compra_service.ConfiguracionService") as cfg_cls,
            patch("app.services.orden_compra_service.AuditoriaService") as audit_cls,
        ):
            repo = repo_cls.return_value
            prov_repo = prov_repo_cls.return_value
            cfg = cfg_cls.return_value
            audit = audit_cls.return_value
            cfg.obtener_configuracion.return_value = _make_config()
            cfg.generar_siguiente_secuencial.return_value = "OC-0000001"
            service = OrdenCompraService(db)
            yield SimpleNamespace(
                db=db,
                repo=repo,
                prov_repo=prov_repo,
                cfg=cfg,
                audit=audit,
                service=service,
            )

    def test_crear_calcula_decimal_exacto_iva_15_y_0_y_genera_secuencial(self, ctx):
        prov = _make_proveedor(id_proveedor=1, razon_social="Comercializadora S.A.")
        prod_15 = _make_producto(id_producto=1, sku="SKU-15", nombre="Aceite", iva_tarifa=Decimal("15.00"))
        prod_0 = _make_producto(id_producto=2, sku="SKU-0", nombre="Leche", iva_tarifa=Decimal("0.00"))

        ctx.prov_repo.find_by_id.return_value = prov
        ctx.repo.find_producto_by_id.side_effect = lambda pid: {1: prod_15, 2: prod_0}.get(pid)

        def _fake_save(orden):
            orden.id_orden = 100
            orden.proveedor = prov
            for idx, det in enumerate(orden.detalles, start=1):
                det.id_detalle_oc = idx
                det.producto = {1: prod_15, 2: prod_0}[det.id_producto]
            return orden

        ctx.repo.save.side_effect = _fake_save

        # 3 * 1.335 -> rounded HALF_UP = 1.34 -> subtotal_linea = 4.02, IVA 15% = 0.60, total = 4.62
        # 5 * 1.10  -> subtotal_linea = 5.50, IVA 0% = 0.00, total = 5.50
        # Subtotal = 9.52, IVA total = 0.60, Total = 10.12
        req = OrdenCompraCreateRequest(
            id_proveedor=1,
            detalles=[
                DetalleOrdenCompraRequest(id_producto=1, cantidad_solicitada=3, precio_costo=Decimal("1.335")),
                DetalleOrdenCompraRequest(id_producto=2, cantidad_solicitada=5, precio_costo=Decimal("1.10")),
            ],
        )

        resp = ctx.service.crear(req, id_usuario_actor=7)

        assert resp.id_orden == 100
        assert resp.secuencial == "OC-0000001"
        assert resp.estado == ESTADO_OC_PENDIENTE
        assert resp.subtotal_iva_general == Decimal("4.02")
        assert resp.subtotal_iva_cero == Decimal("5.50")
        assert resp.subtotal == Decimal("9.52")
        assert resp.iva_total == Decimal("0.60")
        assert resp.total == Decimal("10.12")
        assert resp.detalles[0].iva_tarifa == Decimal("15.00")
        assert resp.detalles[0].iva_linea == Decimal("0.60")
        assert resp.detalles[0].total_linea == Decimal("4.62")
        assert resp.detalles[1].iva_tarifa == Decimal("0.00")
        assert resp.detalles[1].iva_linea == Decimal("0.00")
        assert resp.detalles[1].total_linea == Decimal("5.50")

        ctx.cfg.generar_siguiente_secuencial.assert_called_once_with("ORDEN_COMPRA")
        ctx.repo.save.assert_called_once()
        orden_guardada = ctx.repo.save.call_args.args[0]
        assert orden_guardada.total == Decimal("10.12")
        assert ctx.db.add.call_count == 2
        assert all(
            isinstance(call.args[0], HistorialCostoProveedor)
            for call in ctx.db.add.call_args_list
        )
        ctx.audit.registrar_evento.assert_called_once()

    def test_crear_usa_costo_asociacion_activa_o_fallback_producto(self, ctx):
        prov = _make_proveedor(id_proveedor=1)
        prod_con_asoc = _make_producto(
            id_producto=1, precio_costo=Decimal("2.00"), iva_tarifa=Decimal("0.00")
        )
        prod_sin_asoc = _make_producto(
            id_producto=2, precio_costo=Decimal("3.00"), iva_tarifa=Decimal("0.00")
        )
        ctx.prov_repo.find_by_id.return_value = prov
        ctx.repo.find_producto_by_id.side_effect = lambda pid: {1: prod_con_asoc, 2: prod_sin_asoc}.get(pid)
        ctx.repo.find_asociacion_proveedor_producto.side_effect = lambda _prov, pid: (
            SimpleNamespace(activo=True, costo_referencia=Decimal("1.75"))
            if pid == 1
            else SimpleNamespace(activo=False, costo_referencia=Decimal("0.99"))
        )

        def _fake_save(orden):
            orden.id_orden = 101
            orden.proveedor = prov
            for idx, det in enumerate(orden.detalles, start=1):
                det.id_detalle_oc = idx
                det.producto = {1: prod_con_asoc, 2: prod_sin_asoc}[det.id_producto]
            return orden

        ctx.repo.save.side_effect = _fake_save
        req = OrdenCompraCreateRequest(
            id_proveedor=1,
            detalles=[
                DetalleOrdenCompraRequest(id_producto=1, cantidad_solicitada=2),
                DetalleOrdenCompraRequest(id_producto=2, cantidad_solicitada=1),
            ],
        )

        resp = ctx.service.crear(req, id_usuario_actor=1)

        assert resp.detalles[0].precio_costo == Decimal("1.75")
        assert resp.detalles[1].precio_costo == Decimal("3.00")
        assert resp.total == Decimal("6.50")

    def test_crear_no_genera_secuencial_si_falla_proveedor(self, ctx):
        ctx.prov_repo.find_by_id.return_value = None
        req = OrdenCompraCreateRequest(
            id_proveedor=99,
            detalles=[DetalleOrdenCompraRequest(id_producto=1, cantidad_solicitada=1)],
        )
        with pytest.raises(ResourceNotFoundException) as exc_nf:
            ctx.service.crear(req, id_usuario_actor=1)
        assert exc_nf.value.campo == "id_proveedor"

        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=99, activo=False)
        with pytest.raises(BusinessException) as exc_inact:
            ctx.service.crear(req, id_usuario_actor=1)
        assert exc_inact.value.campo == "id_proveedor"

        ctx.cfg.generar_siguiente_secuencial.assert_not_called()
        ctx.repo.save.assert_not_called()

    def test_crear_no_genera_secuencial_si_detalles_vacios_o_duplicados(self, ctx):
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1)

        req_vacio = OrdenCompraCreateRequest.model_construct(id_proveedor=1, detalles=[])
        with pytest.raises(BusinessException) as exc_vacio:
            ctx.service.crear(req_vacio, id_usuario_actor=1)
        assert exc_vacio.value.campo == "detalles"

        req_dup = OrdenCompraCreateRequest(
            id_proveedor=1,
            detalles=[
                DetalleOrdenCompraRequest(id_producto=1, cantidad_solicitada=2, precio_costo=Decimal("1.00")),
                DetalleOrdenCompraRequest(id_producto=1, cantidad_solicitada=3, precio_costo=Decimal("1.00")),
            ],
        )
        ctx.repo.find_producto_by_id.return_value = _make_producto(id_producto=1)
        with pytest.raises(BusinessException) as exc_dup:
            ctx.service.crear(req_dup, id_usuario_actor=1)
        assert exc_dup.value.campo == "detalles"
        assert "duplicado" in str(exc_dup.value)

        ctx.cfg.generar_siguiente_secuencial.assert_not_called()
        ctx.repo.save.assert_not_called()

    def test_crear_no_genera_secuencial_si_producto_inexistente_inactivo_o_costo_cero(self, ctx):
        ctx.prov_repo.find_by_id.return_value = _make_proveedor(id_proveedor=1)
        req = OrdenCompraCreateRequest(
            id_proveedor=1,
            detalles=[DetalleOrdenCompraRequest(id_producto=1, cantidad_solicitada=2)],
        )

        ctx.repo.find_producto_by_id.return_value = None
        with pytest.raises(ResourceNotFoundException) as exc_nf:
            ctx.service.crear(req, id_usuario_actor=1)
        assert exc_nf.value.campo == "id_producto"

        ctx.repo.find_producto_by_id.return_value = _make_producto(id_producto=1, activo=False)
        with pytest.raises(BusinessException) as exc_inact:
            ctx.service.crear(req, id_usuario_actor=1)
        assert exc_inact.value.campo == "id_producto"

        ctx.repo.find_producto_by_id.return_value = _make_producto(
            id_producto=1, activo=True, precio_costo=Decimal("0.00")
        )
        ctx.repo.find_asociacion_proveedor_producto.return_value = None
        with pytest.raises(BusinessException) as exc_costo:
            ctx.service.crear(req, id_usuario_actor=1)
        assert exc_costo.value.campo == "precio_costo"

        ctx.cfg.generar_siguiente_secuencial.assert_not_called()
        ctx.repo.save.assert_not_called()

    def test_obtener_por_id_y_listar_con_validaciones(self, ctx):
        ctx.repo.find_by_id.return_value = None
        with pytest.raises(ResourceNotFoundException) as exc_oc:
            ctx.service.obtener_por_id(50)
        assert exc_oc.value.campo == "id_orden"

        ctx.prov_repo.find_by_id.return_value = None
        with pytest.raises(ResourceNotFoundException) as exc_prov:
            ctx.service.listar(id_proveedor=50)
        assert exc_prov.value.campo == "id_proveedor"

        with pytest.raises(BusinessException) as exc_est:
            ctx.service.listar(estado="Inventado")
        assert exc_est.value.campo == "estado"

        with pytest.raises(BusinessException) as exc_fechas:
            ctx.service.listar(desde=datetime(2027, 1, 1), hasta=datetime(2026, 1, 1))
        assert exc_fechas.value.campo == "desde"

        orden = SimpleNamespace(
            id_orden=1,
            id_proveedor=1,
            proveedor=_make_proveedor(),
            id_usuario=1,
            secuencial="OC-0000001",
            estado=ESTADO_OC_ENVIADA,
            fecha_emision=datetime(2026, 5, 1),
            detalles=[],
        )
        ctx.prov_repo.find_by_id.return_value = _make_proveedor()
        ctx.repo.find_by_filters.return_value = [orden]
        ctx.repo.find_by_id.return_value = orden

        assert ctx.service.obtener_por_id(1).secuencial == "OC-0000001"
        lista = ctx.service.listar(id_proveedor=1, estado="  enviada  ")
        assert len(lista) == 1
        assert lista[0].estado == ESTADO_OC_ENVIADA
        ctx.repo.find_by_filters.assert_called_once_with(
            id_proveedor=1, estado=ESTADO_OC_ENVIADA, desde=None, hasta=None
        )

    @pytest.mark.parametrize(
        ("origen", "destino"),
        [
            (ESTADO_OC_PENDIENTE, ESTADO_OC_ENVIADA),
            (ESTADO_OC_PENDIENTE, ESTADO_OC_ANULADA),
            (ESTADO_OC_ENVIADA, ESTADO_OC_RECIBIDA_PARCIAL),
            (ESTADO_OC_ENVIADA, ESTADO_OC_RECIBIDA_TOTAL),
            (ESTADO_OC_ENVIADA, ESTADO_OC_ANULADA),
            (ESTADO_OC_RECIBIDA_PARCIAL, ESTADO_OC_RECIBIDA_PARCIAL),
            (ESTADO_OC_RECIBIDA_PARCIAL, ESTADO_OC_RECIBIDA_TOTAL),
        ],
    )
    def test_cambiar_estado_transiciones_validas(self, ctx, origen, destino):
        orden = SimpleNamespace(
            id_orden=10,
            id_proveedor=1,
            proveedor=_make_proveedor(),
            id_usuario=1,
            secuencial="OC-0000010",
            estado=origen,
            fecha_emision=datetime(2026, 5, 1),
            detalles=[],
        )
        ctx.repo.find_by_id.return_value = orden
        ctx.repo.save.side_effect = lambda o: o
        req = OrdenCompraEstadoRequest(estado=destino, observacion="  Cambio autorizado  ")

        resp = ctx.service.cambiar_estado(10, req, id_usuario_actor=3)

        assert resp.estado == destino
        assert orden.estado == destino
        ctx.repo.save.assert_called_once_with(orden)
        ctx.audit.registrar_evento.assert_called_once()
        detalle_audit = ctx.audit.registrar_evento.call_args.args[3]
        assert f"'{origen}' -> '{destino}'" in detalle_audit
        assert "Cambio autorizado" in detalle_audit

    @pytest.mark.parametrize(
        ("origen", "destino"),
        [
            (ESTADO_OC_PENDIENTE, ESTADO_OC_RECIBIDA_PARCIAL),
            (ESTADO_OC_PENDIENTE, ESTADO_OC_RECIBIDA_TOTAL),
            (ESTADO_OC_ENVIADA, ESTADO_OC_PENDIENTE),
            (ESTADO_OC_RECIBIDA_PARCIAL, ESTADO_OC_PENDIENTE),
            (ESTADO_OC_RECIBIDA_PARCIAL, ESTADO_OC_ENVIADA),
            (ESTADO_OC_RECIBIDA_PARCIAL, ESTADO_OC_ANULADA),
            *[(ESTADO_OC_RECIBIDA_TOTAL, e) for e in ESTADOS_ORDEN_COMPRA],
            *[(ESTADO_OC_ANULADA, e) for e in ESTADOS_ORDEN_COMPRA],
        ],
    )
    def test_cambiar_estado_transiciones_invalidas_y_terminales(self, ctx, origen, destino):
        orden = SimpleNamespace(
            id_orden=10,
            id_proveedor=1,
            proveedor=_make_proveedor(),
            id_usuario=1,
            secuencial="OC-0000010",
            estado=origen,
            fecha_emision=datetime(2026, 5, 1),
            detalles=[],
        )
        ctx.repo.find_by_id.return_value = orden
        req = OrdenCompraEstadoRequest(estado=destino)

        with pytest.raises(BusinessException) as exc_info:
            ctx.service.cambiar_estado(10, req, id_usuario_actor=3)

        assert exc_info.value.campo == "estado"
        assert origen in str(exc_info.value)
        assert destino in str(exc_info.value)
        ctx.repo.save.assert_not_called()
        ctx.audit.registrar_evento.assert_not_called()

    def test_cambiar_estado_orden_inexistente(self, ctx):
        ctx.repo.find_by_id.return_value = None

        with pytest.raises(ResourceNotFoundException) as exc_info:
            ctx.service.cambiar_estado(404, OrdenCompraEstadoRequest(estado="Enviada"), 1)

        assert exc_info.value.campo == "id_orden"


# ---------------------------------------------------------------------------
# 4. RecepcionCompraService
# ---------------------------------------------------------------------------

class TestRecepcionCompraService:
    @pytest.fixture
    def ctx(self):
        db = MagicMock()
        with (
            patch("app.services.recepcion_compra_service.RecepcionCompraRepository") as repo_cls,
            patch("app.services.recepcion_compra_service.OrdenCompraRepository") as orden_repo_cls,
            patch("app.services.recepcion_compra_service.AuditoriaService") as audit_cls,
        ):
            repo = repo_cls.return_value
            orden_repo = orden_repo_cls.return_value
            audit = audit_cls.return_value
            service = RecepcionCompraService(db)
            yield SimpleNamespace(
                db=db,
                repo=repo,
                orden_repo=orden_repo,
                audit=audit,
                service=service,
            )

    @staticmethod
    def _make_orden(estado: str = ESTADO_OC_ENVIADA, detalles=None, secuencial: str = "OC-0000001"):
        if detalles is None:
            detalles = [
                SimpleNamespace(
                    id_producto=10,
                    cantidad_solicitada=10,
                    precio_costo=Decimal("2.00"),
                )
            ]
        return SimpleNamespace(
            id_orden=1,
            secuencial=secuencial,
            estado=estado,
            detalles=detalles,
        )

    def test_listar_y_obtener_recepciones(self, ctx):
        ctx.orden_repo.find_by_id.return_value = None
        with pytest.raises(ResourceNotFoundException) as exc_ord:
            ctx.service.listar(id_orden=99)
        assert exc_ord.value.campo == "id_orden"

        ctx.repo.find_by_id.return_value = None
        with pytest.raises(ResourceNotFoundException) as exc_rec:
            ctx.service.obtener_por_id(99)
        assert exc_rec.value.campo == "id_recepcion"

        rec = SimpleNamespace(
            id_recepcion=5,
            id_orden=1,
            orden=self._make_orden(),
            id_usuario=2,
            numero_factura="001-002-000000001",
            observaciones="OK",
            fecha_recepcion=datetime(2026, 6, 1),
            detalles=[
                SimpleNamespace(
                    id_detalle_recepcion=1,
                    id_producto=10,
                    producto=_make_producto(id_producto=10, sku="SKU-10"),
                    lote="LOT-1",
                    fecha_caducidad=date(2027, 6, 1),
                    cantidad_esperada=10,
                    cantidad_recibida=10,
                    cantidad_ingresada_stock=10,
                    precio_costo=Decimal("2.0"),
                    tipo_discrepancia=None,
                    cantidad_discrepancia=0,
                    observacion_discrepancia=None,
                )
            ],
        )
        ctx.orden_repo.find_by_id.return_value = self._make_orden()
        ctx.repo.find_all.return_value = [rec]
        ctx.repo.find_by_id.return_value = rec

        lista = ctx.service.listar(id_orden=1)
        una = ctx.service.obtener_por_id(5)
        assert len(lista) == 1
        assert una.detalles[0].precio_costo == Decimal("2.00")
        assert una.detalles[0].producto_sku == "SKU-10"

    def test_listar_kardex_producto_valido_e_inexistente(self, ctx):
        ctx.orden_repo.find_producto_by_id.return_value = None
        with pytest.raises(ResourceNotFoundException) as exc_nf:
            ctx.service.listar_kardex_producto(555)
        assert exc_nf.value.campo == "id_producto"

        mov = SimpleNamespace(
            id_movimiento=1,
            id_producto=10,
            id_usuario=2,
            tipo="ENTRADA_COMPRA",
            cantidad=6,
            saldo_anterior=10,
            saldo_resultante=16,
            motivo="Recepción OC-0000001",
            fecha_hora=datetime(2026, 6, 1, 12, 0),
        )
        ctx.orden_repo.find_producto_by_id.return_value = _make_producto(id_producto=10)
        ctx.repo.find_kardex_by_producto.return_value = [mov]

        res = ctx.service.listar_kardex_producto(10)

        assert len(res) == 1
        assert res[0].tipo == "ENTRADA_COMPRA"
        assert res[0].saldo_anterior == 10
        assert res[0].saldo_resultante == 16
        ctx.repo.find_kardex_by_producto.assert_called_once_with(10)

    @pytest.mark.parametrize(
        "estado_bloqueado",
        [ESTADO_OC_PENDIENTE, ESTADO_OC_RECIBIDA_TOTAL, ESTADO_OC_ANULADA],
    )
    def test_registrar_bloqueado_si_orden_no_es_enviada_ni_parcial(self, ctx, estado_bloqueado):
        ctx.orden_repo.find_by_id.return_value = self._make_orden(estado=estado_bloqueado)
        req = RecepcionCompraCreateRequest(
            id_orden=1,
            numero_factura="001-002-000000010",
            detalles=[DetalleRecepcionRequest(id_producto=10, lote="L1", cantidad_recibida=5)],
        )

        with pytest.raises(BusinessException) as exc_info:
            ctx.service.registrar(req, id_usuario_actor=2)

        assert exc_info.value.campo == "estado"
        assert estado_bloqueado in str(exc_info.value)
        ctx.db.commit.assert_not_called()
        ctx.audit.registrar_evento.assert_not_called()

    def test_registrar_orden_inexistente_y_factura_vacia(self, ctx):
        req = RecepcionCompraCreateRequest(
            id_orden=99,
            numero_factura="001-002-000000010",
            detalles=[DetalleRecepcionRequest(id_producto=10, lote="L1", cantidad_recibida=5)],
        )
        ctx.orden_repo.find_by_id.return_value = None
        with pytest.raises(ResourceNotFoundException) as exc_nf:
            ctx.service.registrar(req, id_usuario_actor=1)
        assert exc_nf.value.campo == "id_orden"

        ctx.orden_repo.find_by_id.return_value = self._make_orden(estado=ESTADO_OC_ENVIADA)
        req_vacia = RecepcionCompraCreateRequest(
            id_orden=1,
            numero_factura="   ",
            detalles=[DetalleRecepcionRequest(id_producto=10, lote="L1", cantidad_recibida=5)],
        )
        with pytest.raises(BusinessException) as exc_fac:
            ctx.service.registrar(req_vacia, id_usuario_actor=1)
        assert exc_fac.value.campo == "numero_factura"

    def test_registrar_descuenta_producto_danado_registra_kardex_y_auditoria(self, ctx):
        orden = self._make_orden(estado=ESTADO_OC_ENVIADA)
        prod = _make_producto(id_producto=10, sku="SKU-10", nombre="Yogurt 1L", stock_actual=10)
        ctx.orden_repo.find_by_id.return_value = orden
        ctx.orden_repo.find_producto_by_id.return_value = prod
        ctx.repo.sum_ingresado_por_orden.return_value = {}

        def _fake_refresh(rec: RecepcionCompra):
            rec.id_recepcion = 77
            rec.orden = orden
            for idx, d in enumerate(rec.detalles, start=1):
                d.id_detalle_recepcion = idx
                d.producto = prod

        ctx.db.refresh.side_effect = _fake_refresh

        req = RecepcionCompraCreateRequest(
            id_orden=1,
            numero_factura=" 001-002-000000101 ",
            observaciones=" Entrega parcial ",
            detalles=[
                DetalleRecepcionRequest(
                    id_producto=10,
                    lote=" LOT-Y01 ",
                    fecha_caducidad=date(2027, 2, 15),
                    cantidad_recibida=8,
                    tipo_discrepancia="producto dañado",
                    cantidad_discrepancia=2,
                    observacion_discrepancia=" 2 envases rotos ",
                )
            ],
        )

        resp = ctx.service.registrar(req, id_usuario_actor=6)

        assert resp.id_recepcion == 77
        assert resp.numero_factura == "001-002-000000101"
        assert resp.estado_orden_actualizado == ESTADO_OC_RECIBIDA_PARCIAL
        assert orden.estado == ESTADO_OC_RECIBIDA_PARCIAL
        det = resp.detalles[0]
        assert det.lote == "LOT-Y01"
        assert det.cantidad_esperada == 10
        assert det.cantidad_recibida == 8
        assert det.cantidad_ingresada_stock == 6
        assert det.tipo_discrepancia == DISCREPANCIA_DANADO
        assert det.cantidad_discrepancia == 2
        assert det.observacion_discrepancia == "2 envases rotos"
        assert prod.stock_actual == 16

        # Verifica objetos agregados a la sesión: 1 RecepcionCompra + 1 MovimientoKardex
        agregados = [c.args[0] for c in ctx.db.add.call_args_list]
        kardex_objs = [o for o in agregados if isinstance(o, MovimientoKardex)]
        assert len(kardex_objs) == 1
        assert kardex_objs[0].tipo == "ENTRADA_COMPRA"
        assert kardex_objs[0].cantidad == 6
        assert kardex_objs[0].saldo_anterior == 10
        assert kardex_objs[0].saldo_resultante == 16
        assert "Producto dañado: 2" in kardex_objs[0].motivo

        ctx.db.commit.assert_called_once()
        ctx.db.refresh.assert_called_once()
        ctx.db.rollback.assert_not_called()
        ctx.audit.registrar_evento.assert_called_once()
        audit_args = ctx.audit.registrar_evento.call_args.args
        assert audit_args[0] == 6
        assert audit_args[1] == "COMPRAS"
        assert audit_args[2] == "REGISTRAR_RECEPCION_COMPRA"
        assert "Producto dañado(2)" in audit_args[3]

    def test_registrar_faltante_y_sobrante_completan_orden(self, ctx):
        orden = self._make_orden(
            estado=ESTADO_OC_RECIBIDA_PARCIAL,
            detalles=[
                SimpleNamespace(id_producto=10, cantidad_solicitada=10, precio_costo=Decimal("2.00")),
                SimpleNamespace(id_producto=20, cantidad_solicitada=10, precio_costo=Decimal("1.00")),
            ],
        )
        prod_a = _make_producto(id_producto=10, stock_actual=16)
        prod_b = _make_producto(id_producto=20, stock_actual=11)
        ctx.orden_repo.find_by_id.return_value = orden
        ctx.orden_repo.find_producto_by_id.side_effect = lambda pid: {10: prod_a, 20: prod_b}.get(pid)
        ctx.repo.sum_ingresado_por_orden.return_value = {10: 6, 20: 6}

        def _fake_refresh(rec: RecepcionCompra):
            rec.id_recepcion = 78
            rec.orden = orden
            for idx, d in enumerate(rec.detalles, start=1):
                d.id_detalle_recepcion = idx
                d.producto = {10: prod_a, 20: prod_b}[d.id_producto]

        ctx.db.refresh.side_effect = _fake_refresh

        req = RecepcionCompraCreateRequest(
            id_orden=1,
            numero_factura="001-002-000000102",
            detalles=[
                # Faltante explícito sin cantidad_discrepancia -> auto-calcula 4 - 4 = 0
                DetalleRecepcionRequest(
                    id_producto=10, lote="LOT-A2", cantidad_recibida=4, tipo_discrepancia=DISCREPANCIA_FALTANTE
                ),
                # Sin tipo_discrepancia pero excede lo esperado (4) -> auto-detecta Sobrante(2)
                DetalleRecepcionRequest(id_producto=20, lote="LOT-B2", cantidad_recibida=6),
            ],
        )

        resp = ctx.service.registrar(req, id_usuario_actor=6)

        assert resp.estado_orden_actualizado == ESTADO_OC_RECIBIDA_TOTAL
        assert prod_a.stock_actual == 20
        assert prod_b.stock_actual == 17
        assert resp.detalles[0].tipo_discrepancia == DISCREPANCIA_FALTANTE
        assert resp.detalles[0].cantidad_discrepancia == 0
        assert resp.detalles[1].tipo_discrepancia == DISCREPANCIA_SOBRANTE
        assert resp.detalles[1].cantidad_discrepancia == 2
        ctx.db.commit.assert_called_once()
        ctx.audit.registrar_evento.assert_called_once()

    def test_registrar_todo_danado_no_crea_kardex_ni_cambia_stock(self, ctx):
        orden = self._make_orden(estado=ESTADO_OC_ENVIADA)
        prod = _make_producto(id_producto=10, stock_actual=10)
        ctx.orden_repo.find_by_id.return_value = orden
        ctx.orden_repo.find_producto_by_id.return_value = prod
        ctx.repo.sum_ingresado_por_orden.return_value = {}

        def _fake_refresh(rec: RecepcionCompra):
            rec.id_recepcion = 79
            rec.orden = orden
            for idx, d in enumerate(rec.detalles, start=1):
                d.id_detalle_recepcion = idx
                d.producto = prod

        ctx.db.refresh.side_effect = _fake_refresh

        req = RecepcionCompraCreateRequest(
            id_orden=1,
            numero_factura="001-002-000000103",
            detalles=[
                DetalleRecepcionRequest(
                    id_producto=10,
                    lote="LOT-D",
                    cantidad_recibida=3,
                    tipo_discrepancia=DISCREPANCIA_DANADO,
                    cantidad_discrepancia=3,
                )
            ],
        )

        resp = ctx.service.registrar(req, id_usuario_actor=6)

        assert resp.detalles[0].cantidad_ingresada_stock == 0
        assert prod.stock_actual == 10
        assert orden.estado == ESTADO_OC_ENVIADA
        agregados = [c.args[0] for c in ctx.db.add.call_args_list]
        assert not any(isinstance(o, MovimientoKardex) for o in agregados)
        ctx.db.commit.assert_called_once()

    def test_registrar_errores_validacion_detalle_ejecutan_rollback(self, ctx):
        orden = self._make_orden(estado=ESTADO_OC_ENVIADA)
        ctx.orden_repo.find_by_id.return_value = orden
        ctx.repo.sum_ingresado_por_orden.return_value = {}

        casos = [
            # Producto duplicado en la misma recepción
            (
                RecepcionCompraCreateRequest(
                    id_orden=1,
                    numero_factura="F-1",
                    detalles=[
                        DetalleRecepcionRequest(id_producto=10, lote="L1", cantidad_recibida=2),
                        DetalleRecepcionRequest(id_producto=10, lote="L2", cantidad_recibida=2),
                    ],
                ),
                "detalles",
            ),
            # Producto ajeno a la orden
            (
                RecepcionCompraCreateRequest(
                    id_orden=1,
                    numero_factura="F-1",
                    detalles=[DetalleRecepcionRequest(id_producto=999, lote="L1", cantidad_recibida=2)],
                ),
                "id_producto",
            ),
            # Lote vacío tras strip
            (
                RecepcionCompraCreateRequest(
                    id_orden=1,
                    numero_factura="F-1",
                    detalles=[DetalleRecepcionRequest(id_producto=10, lote="   ", cantidad_recibida=2)],
                ),
                "lote",
            ),
            # Tipo de discrepancia inválido
            (
                RecepcionCompraCreateRequest(
                    id_orden=1,
                    numero_factura="F-1",
                    detalles=[
                        DetalleRecepcionRequest(
                            id_producto=10, lote="L1", cantidad_recibida=2, tipo_discrepancia="Robado"
                        )
                    ],
                ),
                "tipo_discrepancia",
            ),
            # Producto dañado sin cantidad_discrepancia > 0
            (
                RecepcionCompraCreateRequest(
                    id_orden=1,
                    numero_factura="F-1",
                    detalles=[
                        DetalleRecepcionRequest(
                            id_producto=10,
                            lote="L1",
                            cantidad_recibida=5,
                            tipo_discrepancia=DISCREPANCIA_DANADO,
                            cantidad_discrepancia=0,
                        )
                    ],
                ),
                "cantidad_discrepancia",
            ),
            # Cantidad dañada supera cantidad recibida
            (
                RecepcionCompraCreateRequest(
                    id_orden=1,
                    numero_factura="F-1",
                    detalles=[
                        DetalleRecepcionRequest(
                            id_producto=10,
                            lote="L1",
                            cantidad_recibida=2,
                            tipo_discrepancia=DISCREPANCIA_DANADO,
                            cantidad_discrepancia=5,
                        )
                    ],
                ),
                "cantidad_discrepancia",
            ),
        ]

        for req, campo_esperado in casos:
            ctx.db.reset_mock()
            with pytest.raises(BusinessException) as exc_info:
                ctx.service.registrar(req, id_usuario_actor=1)
            assert exc_info.value.campo == campo_esperado
            ctx.db.rollback.assert_called_once()
            ctx.db.commit.assert_not_called()
            ctx.audit.registrar_evento.assert_not_called()

    def test_registrar_rollback_ante_fallo_transaccional_en_commit(self, ctx):
        orden = self._make_orden(estado=ESTADO_OC_ENVIADA)
        prod = _make_producto(id_producto=10, stock_actual=10)
        ctx.orden_repo.find_by_id.return_value = orden
        ctx.orden_repo.find_producto_by_id.return_value = prod
        ctx.repo.sum_ingresado_por_orden.return_value = {}
        ctx.db.commit.side_effect = RuntimeError("Fallo de conexión durante commit")

        req = RecepcionCompraCreateRequest(
            id_orden=1,
            numero_factura="001-002-000000199",
            detalles=[DetalleRecepcionRequest(id_producto=10, lote="LOT-ERR", cantidad_recibida=4)],
        )

        with pytest.raises(RuntimeError, match="Fallo de conexión durante commit"):
            ctx.service.registrar(req, id_usuario_actor=1)

        ctx.db.commit.assert_called_once()
        ctx.db.rollback.assert_called_once()
        ctx.db.refresh.assert_not_called()
        ctx.audit.registrar_evento.assert_not_called()

    def test_registrar_sobrante_explicito_auto_calcula_discrepancia(self, ctx):
        orden = self._make_orden(estado=ESTADO_OC_ENVIADA)
        prod = _make_producto(id_producto=10, stock_actual=5)
        ctx.orden_repo.find_by_id.return_value = orden
        ctx.orden_repo.find_producto_by_id.return_value = prod
        ctx.repo.sum_ingresado_por_orden.return_value = {}

        def _fake_refresh(rec: RecepcionCompra):
            rec.id_recepcion = 80
            rec.orden = orden
            for idx, d in enumerate(rec.detalles, start=1):
                d.id_detalle_recepcion = idx
                d.producto = prod

        ctx.db.refresh.side_effect = _fake_refresh

        req = RecepcionCompraCreateRequest(
            id_orden=1,
            numero_factura="001-002-000000200",
            detalles=[
                DetalleRecepcionRequest(
                    id_producto=10,
                    lote="LOT-SOB",
                    cantidad_recibida=13,
                    tipo_discrepancia=DISCREPANCIA_SOBRANTE,
                )
            ],
        )

        resp = ctx.service.registrar(req, id_usuario_actor=2)

        assert resp.detalles[0].tipo_discrepancia == DISCREPANCIA_SOBRANTE
        assert resp.detalles[0].cantidad_discrepancia == 3
        assert resp.detalles[0].cantidad_ingresada_stock == 13
        assert prod.stock_actual == 18
        assert resp.estado_orden_actualizado == ESTADO_OC_RECIBIDA_TOTAL

    def test_registrar_producto_inexistente_al_sumar_stock_hace_rollback(self, ctx):
        orden = self._make_orden(estado=ESTADO_OC_ENVIADA)
        ctx.orden_repo.find_by_id.return_value = orden
        ctx.orden_repo.find_producto_by_id.return_value = None
        ctx.repo.sum_ingresado_por_orden.return_value = {}

        req = RecepcionCompraCreateRequest(
            id_orden=1,
            numero_factura="001-002-000000201",
            detalles=[DetalleRecepcionRequest(id_producto=10, lote="LOT-NF", cantidad_recibida=2)],
        )

        with pytest.raises(ResourceNotFoundException) as exc_info:
            ctx.service.registrar(req, id_usuario_actor=1)

        assert exc_info.value.campo == "id_producto"
        ctx.db.rollback.assert_called_once()
        ctx.db.commit.assert_not_called()
        ctx.audit.registrar_evento.assert_not_called()
