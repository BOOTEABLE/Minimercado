"""Pruebas unitarias e integradas de Persona 2: catálogo, inventario, Kardex y etiquetas.

Demuestra el uso conjunto de pytest, unittest, unittest.mock (MagicMock y patch),
doctest (en app/services/producto_service.py e inventario_service.py) y coverage.py
siguiendo los principios FIRST.
"""

import os
import tempfile
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from pydantic import ValidationError

# Permite ejecutar este archivo aisladamente sin reutilizar la BD local del proyecto.
_tmp_db = os.path.join(tempfile.gettempdir(), "minimercado_test_persona2.db")
if "DATABASE_URL" not in os.environ:
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"

from fastapi.testclient import TestClient

from app.config.database import SessionLocal
from app.config.security import crear_token_jwt, session_activity_service
from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.main import app
from app.models.recepcion_compra import DetalleRecepcionCompra, RecepcionCompra
from app.schemas.categoria_schema import CategoriaRequest, CategoriaUpdateRequest
from app.schemas.etiqueta_schema import EtiquetasProductosRequest, ProductoEtiquetaRequest
from app.schemas.kardex_schema import (
    AjusteInventarioRequest,
    MovimientoKardexRequest,
    TomaFisicaRequest,
)
from app.schemas.producto_schema import ProductoRequest, ProductoUpdateRequest
from app.services.categoria_service import CategoriaService
from app.services.etiqueta_service import EtiquetaService
from app.services.inventario_service import InventarioService
from app.services.kardex_service import KardexService
from app.services.producto_service import ProductoService


# =============================================================================
# 1. Suite unitaria con unittest.TestCase + unittest.mock (CategoriaService)
# =============================================================================


class TestCategoriaServiceUnittest(unittest.TestCase):
    """Pruebas unitarias aisladas para CategoriaService con MagicMock y patch."""

    def setUp(self):
        self.db = MagicMock()
        with (
            patch("app.services.categoria_service.CategoriaRepository") as mock_repo_cls,
            patch("app.services.categoria_service.AuditoriaService") as mock_aud_cls,
        ):
            self.mock_repo = mock_repo_cls.return_value
            self.mock_auditoria = mock_aud_cls.return_value
            self.service = CategoriaService(self.db)

    def test_listar_y_unidades_medida(self):
        esperadas = [SimpleNamespace(id_categoria=1, nombre="Bebidas", unidad_medida="LITRO", activo=True)]
        self.mock_repo.find_all.return_value = esperadas

        resultado = self.service.listar(solo_activas=True, buscar="beb")
        unidades = self.service.listar_unidades_medida()

        self.assertEqual(resultado, esperadas)
        self.mock_repo.find_all.assert_called_once_with(solo_activas=True, buscar="beb")
        self.assertTrue(any(u.codigo == "UNIDAD" for u in unidades))
        self.assertGreaterEqual(len(unidades), 5)

    def test_obtener_por_id_encontrada_y_no_encontrada(self):
        cat = SimpleNamespace(id_categoria=7, nombre="Lácteos", unidad_medida="LITRO", activo=True)
        self.mock_repo.find_by_id.return_value = cat
        self.assertIs(self.service.obtener_por_id(7), cat)

        self.mock_repo.find_by_id.return_value = None
        with self.assertRaises(ResourceNotFoundException) as ctx:
            self.service.obtener_por_id(99)
        self.assertEqual(ctx.exception.campo, "id_categoria")

    def test_crear_categoria_exitosa_registra_auditoria(self):
        self.mock_repo.find_by_nombre.return_value = None
        guardada = SimpleNamespace(id_categoria=1, nombre="Bebidas", unidad_medida="LITRO", activo=True)
        self.mock_repo.save.return_value = guardada
        req = CategoriaRequest(nombre="Bebidas", unidad_medida="lt", activo=True)

        resultado = self.service.crear(req, id_usuario_actor=1)

        self.assertIs(resultado, guardada)
        self.mock_repo.save.assert_called_once()
        categoria_enviada = self.mock_repo.save.call_args.args[0]
        self.assertEqual(categoria_enviada.nombre, "Bebidas")
        self.assertEqual(categoria_enviada.unidad_medida, "LITRO")
        self.mock_auditoria.registrar_evento.assert_called_once()
        self.assertEqual(self.mock_auditoria.registrar_evento.call_args.args[2], "CREAR_CATEGORIA")

    def test_crear_categoria_duplicada_lanza_business_exception(self):
        self.mock_repo.find_by_nombre.return_value = SimpleNamespace(id_categoria=1, nombre="Bebidas")
        req = CategoriaRequest(nombre="bebidas", unidad_medida="UNIDAD")

        with self.assertRaises(BusinessException) as ctx:
            self.service.crear(req, id_usuario_actor=1)

        self.assertEqual(ctx.exception.campo, "nombre")
        self.mock_repo.save.assert_not_called()
        self.mock_auditoria.registrar_evento.assert_not_called()

    def test_actualizar_categoria_exitosa_y_duplicada(self):
        actual = SimpleNamespace(id_categoria=2, nombre="Snacks", unidad_medida="UNIDAD", activo=True)
        self.mock_repo.find_by_id.return_value = actual
        self.mock_repo.find_by_nombre.return_value = actual
        self.mock_repo.save.side_effect = lambda c: c

        req_ok = CategoriaUpdateRequest(nombre="Snacks", unidad_medida="PAQUETE", activo=True)
        actualizada = self.service.actualizar(2, req_ok, id_usuario_actor=3)
        self.assertEqual(actualizada.unidad_medida, "PAQUETE")
        self.assertEqual(self.mock_auditoria.registrar_evento.call_args.args[2], "MODIFICAR_CATEGORIA")

        # Otro registro ya tiene ese nombre
        self.mock_repo.find_by_nombre.return_value = SimpleNamespace(id_categoria=9, nombre="Bebidas")
        req_dup = CategoriaUpdateRequest(nombre="Bebidas", unidad_medida="UNIDAD", activo=True)
        with self.assertRaises(BusinessException) as ctx:
            self.service.actualizar(2, req_dup, id_usuario_actor=3)
        self.assertEqual(ctx.exception.campo, "nombre")

    def test_inactivar_y_activar_categoria_borrado_logico(self):
        actual = SimpleNamespace(id_categoria=4, nombre="Panadería", unidad_medida="UNIDAD", activo=True)
        self.mock_repo.find_by_id.return_value = actual
        self.mock_repo.save.side_effect = lambda c: c

        inactivada = self.service.inactivar(4, id_usuario_actor=1)
        self.assertFalse(inactivada.activo)
        self.assertEqual(self.mock_auditoria.registrar_evento.call_args.args[2], "INACTIVAR_CATEGORIA")

        activada = self.service.cambiar_estado(4, True, id_usuario_actor=1)
        self.assertTrue(activada.activo)
        self.assertEqual(self.mock_auditoria.registrar_evento.call_args.args[2], "ACTIVAR_CATEGORIA")
        self.db.delete.assert_not_called()


# =============================================================================
# 2. Suite unitaria con unittest.TestCase + unittest.mock (ProductoService)
# =============================================================================


class TestProductoServiceUnittest(unittest.TestCase):
    """Pruebas unitarias aisladas para ProductoService."""

    def setUp(self):
        self.db = MagicMock()
        with (
            patch("app.services.producto_service.ProductoRepository") as mock_prod_cls,
            patch("app.services.producto_service.CategoriaRepository") as mock_cat_cls,
            patch("app.services.producto_service.AuditoriaService") as mock_aud_cls,
        ):
            self.mock_repo = mock_prod_cls.return_value
            self.mock_categorias = mock_cat_cls.return_value
            self.mock_auditoria = mock_aud_cls.return_value
            self.service = ProductoService(self.db)

    def _producto_base(self, **overrides):
        datos = {
            "id_producto": 10,
            "id_categoria": 1,
            "sku": "BEB-001",
            "codigo_barras": "2000000000015",
            "nombre": "Agua 600ml",
            "precio_costo": Decimal("0.30"),
            "pvp": Decimal("0.75"),
            "iva_tarifa": Decimal("15.00"),
            "stock_actual": 20,
            "stock_minimo": 5,
            "ubicacion": "Percha A1",
            "activo": True,
        }
        datos.update(overrides)
        return SimpleNamespace(**datos)

    def test_ean13_calculo_validacion_y_generacion_con_colision(self):
        self.assertEqual(ProductoService.calcular_digito_verificador("200000000001"), "5")
        self.assertTrue(ProductoService.es_ean13_valido("2000000000015"))
        self.assertFalse(ProductoService.es_ean13_valido("2000000000019"))
        with self.assertRaises(ValueError):
            ProductoService.calcular_digito_verificador("12345")

        self.mock_repo.next_internal_sequence.return_value = 1
        # Primera secuencia colisiona; la segunda está libre
        self.mock_repo.find_by_codigo_barras.side_effect = [SimpleNamespace(id_producto=1), None]
        codigo = self.service.generar_codigo_barras_interno()
        self.assertEqual(codigo, "2000000000022")
        self.assertTrue(ProductoService.es_ean13_valido(codigo))

    def test_listar_y_obtener_por_id(self):
        prod = self._producto_base()
        self.mock_repo.find_all.return_value = [prod]
        self.assertEqual(self.service.listar(solo_activos=True, id_categoria=1, buscar="agua"), [prod])

        self.mock_repo.find_by_id.return_value = prod
        self.assertIs(self.service.obtener_por_id(10), prod)

        self.mock_repo.find_by_id.return_value = None
        with self.assertRaises(ResourceNotFoundException):
            self.service.obtener_por_id(404)

    def test_crear_producto_genera_ean13_interno_si_codigo_es_nulo(self):
        self.mock_categorias.find_by_id.return_value = SimpleNamespace(id_categoria=1, activo=True)
        self.mock_repo.find_by_sku.return_value = None
        self.mock_repo.next_internal_sequence.return_value = 1
        self.mock_repo.find_by_codigo_barras.return_value = None
        self.mock_repo.save.side_effect = lambda p: setattr(p, "id_producto", 11) or p

        req = ProductoRequest(
            id_categoria=1,
            sku="beb-agua",
            codigo_barras=None,
            nombre="Agua mineral",
            precio_costo=Decimal("0.40"),
            pvp=Decimal("0.80"),
            iva_tarifa=Decimal("15.00"),
            stock_actual=10,
            stock_minimo=3,
        )
        creado = self.service.crear(req, id_usuario_actor=1)

        self.assertEqual(creado.sku, "BEB-AGUA")
        self.assertTrue(ProductoService.es_ean13_valido(creado.codigo_barras))
        self.mock_auditoria.registrar_evento.assert_called_once()
        self.assertEqual(self.mock_auditoria.registrar_evento.call_args.args[2], "CREAR_PRODUCTO")

    def test_crear_producto_validaciones_negocio(self):
        req = ProductoRequest(
            id_categoria=1,
            sku="SKU-DUP",
            codigo_barras="2000000000019",  # dígito verificador incorrecto
            nombre="Producto inválido",
            pvp=Decimal("1.00"),
        )
        # Categoría inexistente
        self.mock_categorias.find_by_id.return_value = None
        with self.assertRaises(BusinessException) as ctx:
            self.service.crear(req, 1)
        self.assertEqual(ctx.exception.campo, "id_categoria")

        # Categoría inactiva
        self.mock_categorias.find_by_id.return_value = SimpleNamespace(id_categoria=1, activo=False)
        with self.assertRaises(BusinessException) as ctx:
            self.service.crear(req, 1)
        self.assertEqual(ctx.exception.campo, "id_categoria")

        # SKU duplicado
        self.mock_categorias.find_by_id.return_value = SimpleNamespace(id_categoria=1, activo=True)
        self.mock_repo.find_by_sku.return_value = self._producto_base(id_producto=99)
        with self.assertRaises(BusinessException) as ctx:
            self.service.crear(req, 1)
        self.assertEqual(ctx.exception.campo, "sku")

        # Código EAN-13 inválido
        self.mock_repo.find_by_sku.return_value = None
        with self.assertRaises(BusinessException) as ctx:
            self.service.crear(req, 1)
        self.assertEqual(ctx.exception.campo, "codigo_barras")

        # Código de barras duplicado
        req_dup_ean = req.model_copy(update={"codigo_barras": "2000000000015"})
        self.mock_repo.find_by_codigo_barras.return_value = self._producto_base(id_producto=88)
        with self.assertRaises(BusinessException) as ctx:
            self.service.crear(req_dup_ean, 1)
        self.assertEqual(ctx.exception.campo, "codigo_barras")
        self.mock_repo.save.assert_not_called()

    def test_actualizar_sin_y_con_cambio_de_precio(self):
        prod = self._producto_base(pvp=Decimal("1.00"), iva_tarifa=Decimal("15.00"))
        self.mock_repo.find_by_id.return_value = prod
        self.mock_categorias.find_by_id.return_value = SimpleNamespace(id_categoria=1, activo=True)
        self.mock_repo.find_by_sku.return_value = prod
        self.mock_repo.find_by_codigo_barras.return_value = prod
        self.mock_repo.save.side_effect = lambda p: p
        self.mock_repo.save_con_cambio_precio.side_effect = lambda p, h, a: p

        req_sin_cambio = ProductoUpdateRequest(
            id_categoria=1, sku="BEB-001", codigo_barras="2000000000015",
            nombre="Agua 600ml Editada", precio_costo=Decimal("0.30"),
            pvp=Decimal("1.00"), iva_tarifa=Decimal("15.00"),
            stock_actual=20, stock_minimo=5, activo=True,
        )
        self.service.actualizar(10, req_sin_cambio, id_usuario_actor=1)
        self.mock_repo.save.assert_called_once()
        self.mock_repo.save_con_cambio_precio.assert_not_called()
        self.assertEqual(self.mock_auditoria.registrar_evento.call_args.args[2], "MODIFICAR_PRODUCTO")

        req_con_cambio = req_sin_cambio.model_copy(update={"pvp": Decimal("1.25"), "iva_tarifa": Decimal("0.00")})
        self.service.actualizar(10, req_con_cambio, id_usuario_actor=2)
        self.mock_repo.save_con_cambio_precio.assert_called_once()
        _, historial, auditoria = self.mock_repo.save_con_cambio_precio.call_args.args
        self.assertEqual(historial.pvp_anterior, Decimal("1.00"))
        self.assertEqual(historial.pvp_nuevo, Decimal("1.25"))
        self.assertEqual(auditoria.accion, "CAMBIO_PRECIO_PRODUCTO")

    def test_inactivar_producto_es_borrado_logico(self):
        prod = self._producto_base(activo=True)
        self.mock_repo.find_by_id.return_value = prod
        self.mock_repo.save.side_effect = lambda p: p

        res = self.service.inactivar(10, id_usuario_actor=1)

        self.assertFalse(res.activo)
        self.mock_repo.save.assert_called_once_with(prod)
        self.db.delete.assert_not_called()
        self.assertEqual(self.mock_auditoria.registrar_evento.call_args.args[2], "INACTIVAR_PRODUCTO")

    def test_esquema_producto_valida_pvp_e_iva(self):
        with self.assertRaises(ValidationError):
            ProductoRequest(id_categoria=1, sku="X1", nombre="Malo", pvp=Decimal("0.00"))
        with self.assertRaises(ValidationError):
            ProductoRequest(id_categoria=1, sku="X2", nombre="IVA inválido", pvp=Decimal("1.00"), iva_tarifa=Decimal("120.00"))


# =============================================================================
# 3. Suite unitaria con pytest + unittest.mock (InventarioService)
# =============================================================================


def _crear_inventario_mockeado():
    db = MagicMock()
    with (
        patch("app.services.inventario_service.InventarioRepository") as mock_repo_cls,
        patch("app.services.inventario_service.ConfiguracionRepository") as mock_cfg_cls,
        patch("app.services.inventario_service.AuditoriaService") as mock_aud_cls,
    ):
        service = InventarioService(db)
        return service, mock_repo_cls.return_value, mock_cfg_cls.return_value, mock_aud_cls.return_value


def test_inventario_consultar_stock_y_filtros():
    service, mock_repo, mock_cfg, _ = _crear_inventario_mockeado()
    mock_cfg.find_first.return_value = SimpleNamespace(umbral_stock_bajo_global=10, dias_alerta_caducidad=7)
    cat = SimpleNamespace(id_categoria=1, nombre="Bebidas", unidad_medida="UNIDAD")
    p_agotado = SimpleNamespace(id_producto=1, sku="A1", nombre="Agotado", id_categoria=1, stock_actual=0, stock_minimo=5, ubicacion="P1", activo=True)
    p_bajo = SimpleNamespace(id_producto=2, sku="B1", nombre="Bajo", id_categoria=1, stock_actual=6, stock_minimo=0, ubicacion="P2", activo=True)
    p_normal = SimpleNamespace(id_producto=3, sku="N1", nombre="Normal", id_categoria=1, stock_actual=25, stock_minimo=5, ubicacion="P3", activo=True)
    mock_repo.find_productos_stock.return_value = [(p_agotado, cat), (p_bajo, cat), (p_normal, cat)]

    todos = service.consultar_stock()
    assert [r.estado_stock for r in todos] == ["Agotado", "Stock Bajo", "Normal"]
    assert todos[1].umbral_aplicado == 10  # usa umbral global cuando stock_minimo == 0

    solo_bajos = service.consultar_stock(estado="stock_bajo")
    assert len(solo_bajos) == 1
    assert solo_bajos[0].sku == "B1"

    with pytest.raises(BusinessException) as exc:
        service.consultar_stock(estado="INVALIDO")
    assert exc.value.campo == "estado"

    mock_cfg.find_first.return_value = None
    with pytest.raises(ResourceNotFoundException) as exc_cfg:
        service.consultar_stock()
    assert exc_cfg.value.campo == "configuracion"


def test_inventario_ubicaciones_y_actualizacion():
    service, mock_repo, _, mock_aud = _crear_inventario_mockeado()
    cat = SimpleNamespace(id_categoria=1, nombre="Bebidas")
    prod = SimpleNamespace(id_producto=5, sku="S5", nombre="Jugo", id_categoria=1, ubicacion="Vieja")
    lote = SimpleNamespace(id_producto=5, lote="L-01", fecha_caducidad=date(2027, 1, 10), cantidad_ingresada_stock=12)

    mock_repo.find_productos_stock.return_value = [(prod, cat)]
    mock_repo.find_lotes_por_productos.return_value = [lote]
    lista = service.consultar_ubicaciones()
    assert len(lista) == 1
    assert lista[0].lotes[0].lote == "L-01"

    mock_repo.find_producto_con_categoria.return_value = None
    with pytest.raises(ResourceNotFoundException):
        service.consultar_ubicaciones(id_producto=999)
    with pytest.raises(ResourceNotFoundException):
        service.actualizar_ubicacion(999, "Nueva", 1)

    mock_repo.find_producto_con_categoria.return_value = (prod, cat)
    mock_repo.save_producto.side_effect = lambda p: p
    resp = service.actualizar_ubicacion(5, "Pasillo 2 / Percha B", id_usuario_actor=1)
    assert resp.ubicacion == "Pasillo 2 / Percha B"
    mock_aud.registrar_evento.assert_called_once()
    assert mock_aud.registrar_evento.call_args.args[2] == "ACTUALIZAR_UBICACION"


def test_inventario_alertas_stock_y_caducidad():
    service, mock_repo, mock_cfg, _ = _crear_inventario_mockeado()
    mock_cfg.find_first.return_value = SimpleNamespace(umbral_stock_bajo_global=5, dias_alerta_caducidad=7)
    cat = SimpleNamespace(id_categoria=1, nombre="Lácteos")
    p_agotado = SimpleNamespace(id_producto=1, sku="L1", nombre="Leche", id_categoria=1, stock_actual=0, stock_minimo=3, ubicacion="F1")
    p_bajo = SimpleNamespace(id_producto=2, sku="L2", nombre="Yogurt", id_categoria=1, stock_actual=3, stock_minimo=5, ubicacion="F2")
    p_ok = SimpleNamespace(id_producto=3, sku="L3", nombre="Queso", id_categoria=1, stock_actual=20, stock_minimo=5, ubicacion="F3")
    mock_repo.find_productos_stock.return_value = [(p_agotado, cat), (p_bajo, cat), (p_ok, cat)]

    hoy = date(2026, 12, 28)
    mock_repo.find_lotes_con_caducidad.return_value = [
        (SimpleNamespace(lote="CAD-1", fecha_caducidad=hoy - timedelta(days=2)), p_ok, cat),
        (SimpleNamespace(lote="PROX-1", fecha_caducidad=hoy + timedelta(days=5)), p_ok, cat),
        (SimpleNamespace(lote="LEJOS-1", fecha_caducidad=hoy + timedelta(days=30)), p_ok, cat),
    ]

    with patch("app.services.inventario_service.date") as mock_date:
        mock_date.today.return_value = hoy
        alertas = service.consultar_alertas()

    tipos = [a.tipo for a in alertas]
    assert tipos == ["AGOTADO", "STOCK_BAJO", "CADUCADO", "PROXIMO_A_CADUCAR"]
    assert alertas[2].dias_para_caducar == -2
    assert alertas[3].lote == "PROX-1"


# =============================================================================
# 4. Suite unitaria con pytest + unittest.mock (KardexService)
# =============================================================================


def _crear_kardex_mockeado():
    db = MagicMock()
    with patch("app.services.kardex_service.KardexRepository") as mock_repo_cls:
        service = KardexService(db)
        return service, mock_repo_cls.return_value


def test_kardex_entrada_y_salida_actualizan_saldos_y_auditoria():
    service, mock_repo = _crear_kardex_mockeado()
    producto = SimpleNamespace(id_producto=10, sku="P10", nombre="Arroz", stock_actual=5, activo=True)
    mock_repo.find_producto_for_update.return_value = producto
    mock_repo.guardar_movimiento_atomico.side_effect = lambda p, m, a: m

    req_in = MovimientoKardexRequest(id_producto=10, tipo="ENTRADA", cantidad=7, motivo="Reposición bodega")
    mov_in = service.registrar_movimiento(req_in, id_usuario_actor=1)
    assert mov_in.saldo_anterior == 5
    assert mov_in.saldo_resultante == 12
    assert producto.stock_actual == 12
    auditoria_in = mock_repo.guardar_movimiento_atomico.call_args.args[2]
    assert auditoria_in.accion == "ENTRADA_STOCK"

    req_out = MovimientoKardexRequest(id_producto=10, tipo="SALIDA", cantidad=4, motivo="Merma controlada")
    mov_out = service.registrar_movimiento(req_out, id_usuario_actor=2)
    assert mov_out.saldo_anterior == 12
    assert mov_out.saldo_resultante == 8
    assert producto.stock_actual == 8


def test_kardex_bloquea_stock_negativo():
    service, mock_repo = _crear_kardex_mockeado()
    mock_repo.find_producto_for_update.return_value = SimpleNamespace(
        id_producto=10, sku="P10", nombre="Arroz", stock_actual=5, activo=True
    )
    req = MovimientoKardexRequest(id_producto=10, tipo="SALIDA", cantidad=12, motivo="Exceso de salida")

    with pytest.raises(BusinessException) as exc:
        service.registrar_movimiento(req, id_usuario_actor=1)

    assert exc.value.campo == "cantidad"
    mock_repo.guardar_movimiento_atomico.assert_not_called()


def test_kardex_errores_producto_y_tipo_invalido():
    service, mock_repo = _crear_kardex_mockeado()
    mock_repo.find_producto_for_update.return_value = None
    with pytest.raises(ResourceNotFoundException):
        service.listar_movimientos(99)
    with pytest.raises(ResourceNotFoundException):
        service.toma_fisica(TomaFisicaRequest(id_producto=99, cantidad_fisica=1))

    mock_repo.find_producto_for_update.return_value = SimpleNamespace(id_producto=10, stock_actual=5, activo=False)
    req = MovimientoKardexRequest(id_producto=10, tipo="ENTRADA", cantidad=1, motivo="Producto inactivo")
    with pytest.raises(BusinessException) as exc_inactivo:
        service.registrar_movimiento(req, 1)
    assert exc_inactivo.value.campo == "id_producto"

    mock_repo.find_producto_for_update.return_value = SimpleNamespace(id_producto=10, stock_actual=5, activo=True)
    with pytest.raises(BusinessException) as exc_tipo:
        service._registrar_movimiento(10, "DESCONOCIDO", 1, "Tipo inválido", 1)
    assert exc_tipo.value.campo == "tipo"
    mock_repo.guardar_movimiento_atomico.assert_not_called()


def test_kardex_toma_fisica_y_ajuste_automatico():
    service, mock_repo = _crear_kardex_mockeado()
    producto = SimpleNamespace(id_producto=3, sku="P3", nombre="Azúcar", stock_actual=10, activo=True)
    mock_repo.find_producto_for_update.return_value = producto
    mock_repo.guardar_movimiento_atomico.side_effect = lambda p, m, a: m

    # Conteo igual al sistema
    toma_ok = service.toma_fisica(TomaFisicaRequest(id_producto=3, cantidad_fisica=10))
    assert not toma_ok.requiere_ajuste
    assert toma_ok.tipo_ajuste_sugerido is None

    with pytest.raises(BusinessException) as exc_cero:
        service.ajustar_por_toma_fisica(AjusteInventarioRequest(id_producto=3, cantidad_fisica=10, motivo="Sin diferencia"), 1)
    assert exc_cero.value.campo == "cantidad_fisica"

    # Sobrante -> AJUSTE_ENTRADA
    toma_mas = service.toma_fisica(TomaFisicaRequest(id_producto=3, cantidad_fisica=14))
    assert toma_mas.diferencia == 4
    assert toma_mas.tipo_ajuste_sugerido == "AJUSTE_ENTRADA"

    mov_mas = service.ajustar_por_toma_fisica(
        AjusteInventarioRequest(id_producto=3, cantidad_fisica=14, motivo="Conteo mensual"), 1
    )
    assert mov_mas.tipo == "AJUSTE_ENTRADA"
    assert mov_mas.cantidad == 4
    assert producto.stock_actual == 14

    # Faltante -> AJUSTE_SALIDA
    mov_menos = service.ajustar_por_toma_fisica(
        AjusteInventarioRequest(id_producto=3, cantidad_fisica=11, motivo="Ajuste faltante"), 1
    )
    assert mov_menos.tipo == "AJUSTE_SALIDA"
    assert mov_menos.cantidad == 3
    assert producto.stock_actual == 11

    mock_repo.find_movimientos_por_producto.return_value = [mov_menos, mov_mas]
    assert service.listar_movimientos(3) == [mov_menos, mov_mas]


# =============================================================================
# 5. Suite unitaria con pytest + unittest.mock (EtiquetaService)
# =============================================================================


def _crear_etiqueta_mockeado():
    db = MagicMock()
    with patch("app.services.etiqueta_service.EtiquetaRepository") as mock_repo_cls:
        service = EtiquetaService(db)
        return service, mock_repo_cls.return_value


def test_etiquetas_productos_calculo_pvp_iva_y_errores():
    service, mock_repo = _crear_etiqueta_mockeado()
    cat = SimpleNamespace(unidad_medida="UNIDAD")
    prod = SimpleNamespace(
        id_producto=1, nombre="Café", sku="CAF-1", codigo_barras="2000000000015",
        pvp=Decimal("10.00"), iva_tarifa=Decimal("15.00"), activo=True,
    )
    mock_repo.find_productos_con_categoria.return_value = [(prod, cat)]
    req = EtiquetasProductosRequest(productos=[ProductoEtiquetaRequest(id_producto=1, cantidad_etiquetas=3)])

    etiquetas = service.etiquetas_productos(req)
    assert len(etiquetas) == 1
    assert etiquetas[0].precio_sin_iva == Decimal("10.00")
    assert etiquetas[0].precio_con_iva == Decimal("11.50")
    assert etiquetas[0].cantidad_etiquetas == 3

    # Faltante
    mock_repo.find_productos_con_categoria.return_value = []
    with pytest.raises(ResourceNotFoundException):
        service.etiquetas_productos(req)

    # Producto inactivo
    mock_repo.find_productos_con_categoria.return_value = [(SimpleNamespace(**{**prod.__dict__, "activo": False}), cat)]
    with pytest.raises(BusinessException):
        service.etiquetas_productos(req)

    # Sin código EAN-13
    mock_repo.find_productos_con_categoria.return_value = [(SimpleNamespace(**{**prod.__dict__, "codigo_barras": None}), cat)]
    with pytest.raises(BusinessException) as exc_ean:
        service.etiquetas_productos(req)
    assert exc_ean.value.campo == "codigo_barras"


def test_etiquetas_recepcion_y_cambios_precios():
    service, mock_repo = _crear_etiqueta_mockeado()
    cat = SimpleNamespace(unidad_medida="CAJA")
    prod_ok = SimpleNamespace(
        id_producto=2, nombre="Galletas", sku="GAL-1", codigo_barras="2000000000022",
        pvp=Decimal("2.00"), iva_tarifa=Decimal("15.00"), activo=True,
    )
    prod_inactivo = SimpleNamespace(**{**prod_ok.__dict__, "id_producto": 3, "activo": False})
    recep = SimpleNamespace(id_recepcion=5, fecha_recepcion=datetime(2026, 12, 20, 10, 0))
    mock_repo.find_detalles_recepcion.return_value = [
        (SimpleNamespace(lote="L1", fecha_caducidad=date(2027, 6, 1), cantidad_ingresada_stock=4), prod_ok, cat, recep),
        (SimpleNamespace(lote="L2", fecha_caducidad=date(2027, 6, 1), cantidad_ingresada_stock=0), prod_ok, cat, recep),
        (SimpleNamespace(lote="L3", fecha_caducidad=date(2027, 6, 1), cantidad_ingresada_stock=2), prod_inactivo, cat, recep),
    ]
    etiquetas = service.etiquetas_recepcion(5)
    assert len(etiquetas) == 1
    assert etiquetas[0].lote == "L1"
    assert etiquetas[0].cantidad_etiquetas == 4
    assert etiquetas[0].precio_con_iva == Decimal("2.30")

    mock_repo.find_detalles_recepcion.return_value = []
    mock_repo.existe_recepcion.return_value = True
    assert service.etiquetas_recepcion(5) == []

    mock_repo.existe_recepcion.return_value = False
    with pytest.raises(ResourceNotFoundException):
        service.etiquetas_recepcion(999)

    with pytest.raises(BusinessException) as exc_lim:
        service.cambios_precios(limite=0)
    assert exc_lim.value.campo == "limite"

    historial = SimpleNamespace(
        id_historial_precio=7, pvp_anterior=Decimal("2.00"), pvp_nuevo=Decimal("3.00"),
        iva_tarifa_anterior=Decimal("15.00"), iva_tarifa_nueva=Decimal("0.00"),
        fecha_hora=datetime(2026, 12, 21, 9, 0), id_usuario=1, disponible_reimpresion=True,
    )
    mock_repo.find_historial_precios.return_value = [(historial, prod_ok, cat)]
    cambios = service.cambios_precios(limite=10, solo_disponibles=True, id_producto=2)
    assert len(cambios) == 1
    assert cambios[0].precio_anterior_con_iva == Decimal("2.30")
    assert cambios[0].precio_nuevo_con_iva == Decimal("3.00")


# =============================================================================
# 6. Pruebas integradas existentes (API FastAPI + SQLite aislado)
# =============================================================================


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
    sufijo = f"T6T7-{uuid4().hex[:6].upper()}"
    with TestClient(app) as client:
        assert client.get("/api/categorias").status_code == 401
        headers = _login_admin(client)

        unidades = client.get("/api/categorias/unidades-medida", headers=headers)
        assert unidades.status_code == 200
        assert any(item["codigo"] == "UNIDAD" for item in unidades.json()["data"])

        _, producto = _crear_categoria_producto(client, headers, sufijo)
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
    sufijo = f"T8T10-{uuid4().hex[:6].upper()}"
    lote_prueba = f"P2-LOTE-{sufijo}"
    with TestClient(app) as client:
        headers = _login_admin(client)
        _, producto = _crear_categoria_producto(client, headers, sufijo)
        id_producto = producto["id_producto"]

        stock = client.get("/api/inventario/stock", params={"estado": "Stock Bajo"}, headers=headers)
        assert stock.status_code == 200
        assert any(item["id_producto"] == id_producto for item in stock.json()["data"])

        db = SessionLocal()
        try:
            recepcion = RecepcionCompra(id_orden=1, id_usuario=1, numero_factura=f"P2-TEST-{sufijo}", fecha_recepcion=datetime.now())
            db.add(recepcion)
            db.flush()
            db.add(
                DetalleRecepcionCompra(
                    id_recepcion=recepcion.id_recepcion,
                    id_producto=id_producto,
                    lote=lote_prueba,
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
        assert any(item["tipo"] == "PROXIMO_A_CADUCAR" and item["lote"] == lote_prueba for item in alertas.json()["data"])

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
        assert etiquetas_lote.json()["data"][0]["lote"] == lote_prueba

        historial = client.get("/api/etiquetas-precio/cambios-precio", params={"id_producto": id_producto}, headers=headers)
        assert historial.status_code == 200
        assert historial.json()["data"][0]["pvp_anterior"] == "10.00"
        assert historial.json()["data"][0]["pvp_nuevo"] == "12.00"
