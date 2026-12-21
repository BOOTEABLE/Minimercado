from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config.security import verify_password
from app.exceptions.app_exceptions import BusinessException, ForbiddenException, ResourceNotFoundException
from app.models.configuracion_general import ConfiguracionGeneral
from app.models.promocion import Promocion
from app.models.usuario import Usuario
from app.models.venta import Venta
from app.models.detalle_venta import DetalleVenta
from app.repositories.caja_repository import CajaRepository
from app.services.cliente_service import ClienteService
from app.repositories.promocion_repository import PromocionRepository
from app.repositories.venta_repository import VentaRepository
from app.services.ventas.ports import CajaPort, ClientePort, InventarioPort, PagoPort

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def dinero(value: Decimal) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


class VentasService:
    def __init__(self, db: Session, inventario: InventarioPort | None = None, caja: CajaPort | None = None, cliente: ClientePort | None = None, pago: PagoPort | None = None) -> None:
        self.db = db
        self.repository = VentaRepository(db)
        self.promociones = PromocionRepository(db)
        self.inventario = inventario
        self.caja = caja
        self.cliente = cliente
        self.pago = pago

    def _config(self) -> ConfiguracionGeneral:
        config = self.db.scalar(select(ConfiguracionGeneral).order_by(ConfiguracionGeneral.id_config).limit(1))
        if config is None:
            raise ResourceNotFoundException("No existe configuración general", "configuracion")
        return config

    def calcular_carrito(self, lineas: list[dict], descuento_total: dict | None = None) -> dict:
        config = self._config()
        general, cero = Decimal(config.iva_tarifa_general), Decimal(config.iva_tarifa_cero)
        promociones_hoy = self.promociones.vigentes(date.today())
        lineas_aplicadas = []
        for linea in lineas:
            if self.inventario is not None:
                producto = self.inventario.obtener_producto(linea["id_producto"])
                if not producto or not producto.activo:
                    raise BusinessException("Producto no encontrado o inactivo", "id_producto")
                if int(linea["cantidad"]) > int(producto.stock_actual):
                    raise BusinessException("La cantidad supera el stock disponible", "cantidad")
                if dinero(Decimal(producto.pvp)) != dinero(Decimal(linea["precio_unit"])):
                    raise BusinessException("El precio cambió; actualice el carrito", "precio_unit")
                linea = {**linea, "nombre_producto": producto.nombre, "sku_producto": producto.sku, "codigo_barras": producto.codigo_barras}
            if linea.get("descuento") or linea.get("descuento_regla"):
                self._autorizar_descuento(linea.get("descuento_regla") or linea.get("descuento"))
                lineas_aplicadas.append(linea)
                continue
            promocionada = self.aplicar_promocion(linea, [p for p in promociones_hoy if p.alcance == "producto"])
            lineas_aplicadas.append(promocionada)
        if descuento_total is None:
            promo_total = next((p for p in promociones_hoy if p.alcance == "total"), None)
            if promo_total:
                descuento_total = {"tipo": promo_total.tipo, "valor": Decimal(promo_total.valor)}
        bases = {general: ZERO, cero: ZERO}
        subtotal = ZERO
        items = []
        for linea in lineas_aplicadas:
            cantidad = int(linea["cantidad"])
            if cantidad <= 0:
                raise BusinessException("La cantidad debe ser mayor que cero", "cantidad")
            precio = dinero(Decimal(linea["precio_unit"]))
            tarifa = Decimal(linea["tarifa_iva"])
            if tarifa not in (general, cero):
                raise BusinessException("La tarifa IVA del producto no coincide con la configuración", "tarifa_iva")
            bruto = dinero(precio * cantidad)
            desc = ZERO
            regla_linea = linea.get("descuento_regla") or linea.get("descuento")
            if regla_linea:
                if isinstance(regla_linea, dict):
                    self._autorizar_descuento(regla_linea, bruto)
                desc = dinero(regla_linea) if isinstance(regla_linea, Decimal) else self._monto_descuento(bruto, regla_linea)
            base = dinero(bruto - desc)
            iva = dinero(base * tarifa / Decimal("100"))
            subtotal += bruto
            bases[tarifa] += base
            items.append({**linea, "precio_unit": precio, "subtotal": bruto, "descuento": desc, "base_imponible": base, "iva": iva})
        subtotal = dinero(subtotal)
        descuento = dinero(sum((i["descuento"] for i in items), ZERO))
        if descuento_total:
            base_descuento_total = dinero(subtotal - descuento)
            self._autorizar_descuento(descuento_total, base_descuento_total)
            d = self._monto_descuento(base_descuento_total, descuento_total)
            descuento += d
            # Descuento global se prorratea por valor neto entre líneas; no se acumulan promociones.
            neto_pre_global = sum((i["base_imponible"] for i in items), ZERO)
            remaining = d
            for index, item in enumerate(items):
                share = remaining if index == len(items) - 1 else (dinero(d * item["base_imponible"] / neto_pre_global) if neto_pre_global else ZERO)
                share = min(share, item["base_imponible"], remaining)
                item["descuento"] = dinero(item["descuento"] + share)
                item["base_imponible"] = dinero(item["base_imponible"] - share)
                item["iva"] = dinero(item["base_imponible"] * Decimal(item["tarifa_iva"]) / Decimal("100"))
                remaining = dinero(remaining - share)
            bases = {general: ZERO, cero: ZERO}
            for item in items:
                bases[Decimal(item["tarifa_iva"])] += item["base_imponible"]
        iva_total = dinero(sum((dinero(b * t / Decimal("100")) for t, b in bases.items()), ZERO))
        base15, base0 = bases.get(general, ZERO), bases.get(cero, ZERO)
        return {"lineas": items, "subtotal": subtotal, "descuento": dinero(descuento), "base_iva_15": dinero(base15), "base_iva_0": dinero(base0), "iva_total": iva_total, "total": dinero(base15 + base0 + iva_total)}

    def anular_item_en_proceso(self, id_usuario: int, id_producto: int, cantidad: int) -> dict:
        if cantidad <= 0:
            raise BusinessException("La cantidad anulada debe ser mayor a cero", "cantidad")
        from app.services.auditoria_service import AuditoriaService
        AuditoriaService(self.db).registrar_evento(id_usuario, "VENTAS", "ANULAR_ITEM_CARRITO", f"Producto {id_producto}, cantidad {cantidad} removida del carrito")
        return {"id_producto": id_producto, "cantidad_anulada": cantidad, "estado": "ANULADO"}

    @staticmethod
    def _monto_descuento(base: Decimal, regla: dict) -> Decimal:
        tipo, valor = str(regla["tipo"]).lower(), Decimal(regla["valor"])
        if tipo == "porcentaje":
            if valor > 100:
                raise BusinessException("El porcentaje no puede superar 100", "valor")
            return min(base, dinero(base * valor / Decimal("100")))
        if tipo == "valor":
            return min(base, dinero(valor))
        raise BusinessException("Tipo de descuento inválido", "tipo")

    def aplicar_promocion(self, linea: dict, promociones: list[Promocion], hoy: date | None = None) -> dict:
        """Prioridad: primera promoción vigente por id; no se acumulan promociones."""
        hoy = hoy or date.today()
        for promo in sorted(promociones, key=lambda p: p.id_promocion):
            if not promo.activa or not (promo.fecha_inicio <= hoy <= promo.fecha_fin):
                continue
            if promo.alcance == "producto" and promo.id_producto != linea["id_producto"]:
                continue
            bruto = dinero(Decimal(linea["precio_unit"]) * int(linea["cantidad"]))
            regla = {"tipo": promo.tipo, "valor": Decimal(promo.valor)}
            return {**linea, "descuento": self._monto_descuento(bruto, regla), "id_promocion": promo.id_promocion}
        return linea

    def _autorizar_descuento(self, regla: dict | None, base: Decimal | None = None) -> int | None:
        if not regla:
            return None
        tipo, valor = str(regla["tipo"]).lower(), Decimal(regla["valor"])
        supera_limite = tipo == "porcentaje" and valor > Decimal("15")
        if tipo == "valor" and base is not None:
            supera_limite = valor > dinero(Decimal(base) * Decimal("0.15"))
        if not supera_limite:
            return None
        username, password = regla.get("username_admin"), regla.get("password_admin")
        usuario = self.db.scalar(select(Usuario).where(Usuario.username == username)) if username else None
        if not usuario or not usuario.estado or usuario.bloqueado or not usuario.rol or usuario.rol.nombre.strip().lower() != "administrador" or not password or not verify_password(password, usuario.password_hash):
            raise ForbiddenException("Descuento superior al 15% requiere credenciales válidas de Administrador", "autorizacion")
        return usuario.id_usuario

    def confirmar_venta(self, id_usuario: int, lineas: list[dict], id_cliente: int | None = None, descuento_total: dict | None = None, cliente_data=None, pagos: list[dict] | None = None) -> Venta:
        if not self.inventario:
            raise BusinessException("Adaptador de inventario de Persona 2 no integrado", "inventario")
        if cliente_data is not None:
            cliente = cliente_data
        elif self.cliente is not None:
            cliente = self.cliente.obtener_por_id(id_cliente) if id_cliente is not None else self.cliente.obtener_o_consumidor_final(None)
        else:
            clientes = ClienteService(self.db)
            cliente = clientes.obtener(id_cliente) if id_cliente is not None else clientes.obtener_o_crear_consumidor_final()
        try:
            if self.caja is not None:
                turno = self.caja.obtener_turno_abierto(id_usuario)
            else:
                turno = CajaRepository(self.db).get_turno_abierto_by_usuario(id_usuario)
            if turno is None:
                raise BusinessException("El usuario no tiene caja abierta", "id_turno")
            for linea in lineas:
                actual = self.inventario.obtener_producto(linea["id_producto"])
                if actual is None or not actual.activo or actual.stock_actual < linea["cantidad"]:
                    raise BusinessException("Producto inactivo o stock insuficiente", "stock")
                if dinero(Decimal(actual.pvp)) != dinero(Decimal(linea["precio_unit"])) or Decimal(actual.iva_tarifa) != Decimal(linea["tarifa_iva"]):
                    raise BusinessException("Precio o tarifa cambió; actualice el carrito", "precio_unit")
            config = self.db.scalar(select(ConfiguracionGeneral).order_by(ConfiguracionGeneral.id_config).with_for_update().limit(1))
            if config is None:
                raise ResourceNotFoundException("No existe configuración general", "configuracion")
            autorizadores = set()
            calculo = self.calcular_carrito(lineas, descuento_total)
            for linea in lineas:
                regla = linea.get("descuento_regla") or linea.get("descuento")
                if regla:
                    autorizador = self._autorizar_descuento(regla, dinero(Decimal(linea["precio_unit"]) * int(linea["cantidad"])))
                    if autorizador is not None:
                        autorizadores.add(autorizador)
            base_total_descuento = calculo["subtotal"]
            autorizador_total = self._autorizar_descuento(descuento_total, base_total_descuento)
            if autorizador_total is not None:
                autorizadores.add(autorizador_total)
            actual = config.secuencial_venta
            ticket = f"001-001-{actual:09d}"
            config.secuencial_venta = actual + 1
            venta = Venta(id_turno=turno.id_turno, id_cliente=cliente.id_cliente, id_usuario=id_usuario,
                id_autorizador=next(iter(autorizadores), None), num_ticket=ticket,
                subtotal=calculo["subtotal"], descuento=calculo["descuento"], iva_total=calculo["iva_total"],
                base_iva_15=calculo["base_iva_15"], base_iva_0=calculo["base_iva_0"], total=calculo["total"], estado="COMPLETADA")
            self.repository.agregar(venta)
            for item in calculo["lineas"]:
                producto_actual = self.inventario.obtener_producto(item["id_producto"])
                detalle = DetalleVenta(id_venta=venta.id_venta, id_producto=item["id_producto"], cantidad=item["cantidad"],
                    precio_unit=item["precio_unit"], tarifa_iva=item["tarifa_iva"], descuento=item["descuento"],
                    base_imponible=item["base_imponible"], iva=item["iva"], id_promocion=item.get("id_promocion"),
                    nombre_producto=getattr(producto_actual, "nombre", ""), sku_producto=getattr(producto_actual, "sku", ""),
                    codigo_barras=getattr(producto_actual, "codigo_barras", None))
                self.repository.agregar_detalle(detalle)
                self.inventario.descontar_stock(self.db, item["id_producto"], item["cantidad"], id_usuario, f"Venta {ticket}")
            if pagos is not None:
                if self.pago is None:
                    raise BusinessException("Adaptador de pagos no integrado", "pagos")
                self.pago.registrar_pagos_en_sesion(venta.id_venta, pagos)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        from app.services.auditoria_service import AuditoriaService
        detalle_auditoria = f"Venta {venta.num_ticket} confirmada por total {venta.total}"
        if autorizadores:
            detalle_auditoria += f"; descuentos autorizados por usuarios {sorted(autorizadores)}"
        AuditoriaService(self.db).registrar_evento(id_usuario, "VENTAS", "CONFIRMAR_VENTA", detalle_auditoria)
        return venta

    def comprobante(self, id_venta: int, pagos: list | None = None) -> dict:
        venta = self.repository.obtener(id_venta)
        if venta is None:
            raise ResourceNotFoundException("Venta no encontrada", "id_venta")
        cfg = self._config()
        lineas = self.db.scalars(select(DetalleVenta).where(DetalleVenta.id_venta == id_venta)).all()
        turno = CajaRepository(self.db).get_by_id(venta.id_turno)
        cajero = self.db.get(Usuario, turno.id_usuario) if turno else None
        cliente = ClienteService(self.db).obtener(venta.id_cliente)
        pagos_json = [{"medio_pago": p.get("medio_pago") if isinstance(p, dict) else getattr(p, "medio_pago", None),
            "monto": str(dinero(Decimal(str(p.get("monto", ZERO) if isinstance(p, dict) else getattr(p, "monto", ZERO))))),
            "referencia": p.get("referencia") if isinstance(p, dict) else getattr(p, "referencia", None)} for p in (pagos or [])]
        recibido = dinero(sum((Decimal(p["monto"]) for p in pagos_json), ZERO))
        vuelto = dinero(max(ZERO, recibido - Decimal(venta.total)))
        lineas_json = [{"id_producto": x.id_producto, "nombre": x.nombre_producto, "sku": x.sku_producto,
            "codigo_barras": x.codigo_barras, "cantidad": x.cantidad, "precio_unit": str(dinero(Decimal(x.precio_unit))),
            "descuento": str(dinero(Decimal(x.descuento))), "tarifa_iva": str(Decimal(x.tarifa_iva).quantize(CENT)),
            "base_imponible": str(dinero(Decimal(x.base_imponible))), "iva": str(dinero(Decimal(x.iva))),
            "total": str(dinero(Decimal(x.base_imponible) + Decimal(x.iva)))} for x in lineas]
        return {"establecimiento": {"razon_social": cfg.razon_social, "ruc": cfg.ruc, "direccion": cfg.direccion, "telefono": cfg.telefono, "encabezado": cfg.ticket_encabezado, "pie": cfg.ticket_pie_pagina},
            "id_venta": venta.id_venta, "estado": venta.estado, "secuencial": venta.num_ticket,
            "fecha_hora": venta.fecha_hora.isoformat(), "id_cajero": turno.id_usuario if turno else None,
            "cajero": cajero.nombres_completos if cajero else None,
            "cliente": {"id_cliente": cliente.id_cliente, "identificacion": cliente.identificacion, "nombre": cliente.nombres},
            "lineas": lineas_json, "subtotal": str(dinero(Decimal(venta.subtotal))), "descuento": str(dinero(Decimal(venta.descuento))),
            "base_iva_15": str(dinero(Decimal(venta.base_iva_15))), "base_iva_0": str(dinero(Decimal(venta.base_iva_0))),
            "iva": str(dinero(Decimal(venta.iva_total))), "total": str(dinero(Decimal(venta.total))),
            "pagos": pagos_json, "total_recibido": str(recibido), "vuelto": str(vuelto)}
