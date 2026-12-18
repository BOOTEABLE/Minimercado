from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.configuracion_general import ConfiguracionGeneral
from app.repositories.configuracion_repository import ConfiguracionRepository
from app.schemas.configuracion_schema import (
    EstablecimientoRequest,
    ImpuestosRequest,
    SecuencialesRequest,
    UmbralesRequest,
)
from app.services.auditoria_service import AuditoriaService
from app.utils.identificacion_validator import es_ruc_valido


class ConfiguracionService:
    """Servicio de Parámetros Generales del Minimercado (RF-01.09 al RF-01.12)."""

    def __init__(self, db: Session) -> None:
        self.repository = ConfiguracionRepository(db)
        self.auditoria = AuditoriaService(db)

    def obtener_configuracion(self) -> ConfiguracionGeneral:
        config = self.repository.find_first()
        if not config:
            raise ResourceNotFoundException(
                "No existe una configuración general inicializada en el sistema",
                "configuracion",
            )
        return config

    def actualizar_establecimiento(
        self, request: EstablecimientoRequest, id_usuario_actor: Optional[int]
    ) -> ConfiguracionGeneral:
        ruc = request.ruc.strip()
        if not es_ruc_valido(ruc):
            raise BusinessException("El RUC ecuatoriano de 13 dígitos no es válido", "ruc")

        config = self.obtener_configuracion()
        config.razon_social = request.razon_social.strip()
        config.nombre_comercial = request.nombre_comercial.strip()
        config.ruc = ruc
        config.direccion = request.direccion.strip()
        config.telefono = request.telefono.strip()
        config.logo_url = request.logo_url
        config.actualizado_en = datetime.now()

        guardada = self.repository.save(config)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "ACTUALIZAR_ESTABLECIMIENTO",
            f"Actualizados datos del establecimiento (RF-01.09): {guardada.nombre_comercial} — RUC {guardada.ruc}",
        )
        return guardada

    def actualizar_impuestos(
        self, request: ImpuestosRequest, id_usuario_actor: Optional[int]
    ) -> ConfiguracionGeneral:
        config = self.obtener_configuracion()
        config.moneda = request.moneda.strip().upper()
        config.decimales_moneda = request.decimales_moneda
        config.iva_tarifa_general = request.iva_tarifa_general
        config.iva_tarifa_cero = request.iva_tarifa_cero
        config.actualizado_en = datetime.now()

        guardada = self.repository.save(config)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "ACTUALIZAR_IMPUESTOS",
            f"Actualizados impuestos/moneda (RF-01.10): {guardada.moneda}, "
            f"IVA general={guardada.iva_tarifa_general}%, IVA cero={guardada.iva_tarifa_cero}%",
        )
        return guardada

    def actualizar_secuenciales(
        self, request: SecuencialesRequest, id_usuario_actor: Optional[int]
    ) -> ConfiguracionGeneral:
        config = self.obtener_configuracion()
        config.secuencial_venta = request.secuencial_venta
        config.secuencial_orden_compra = request.secuencial_orden_compra
        config.secuencial_cierre_caja = request.secuencial_cierre_caja
        config.ticket_encabezado = request.ticket_encabezado
        config.ticket_pie_pagina = request.ticket_pie_pagina
        config.actualizado_en = datetime.now()

        guardada = self.repository.save(config)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "ACTUALIZAR_SECUENCIALES",
            f"Actualizados secuenciales (RF-01.11): venta={guardada.secuencial_venta}, "
            f"orden_compra={guardada.secuencial_orden_compra}, cierre_caja={guardada.secuencial_cierre_caja}",
        )
        return guardada

    def actualizar_umbrales(
        self, request: UmbralesRequest, id_usuario_actor: Optional[int]
    ) -> ConfiguracionGeneral:
        config = self.obtener_configuracion()
        config.umbral_stock_bajo_global = request.umbral_stock_bajo_global
        config.dias_alerta_caducidad = request.dias_alerta_caducidad
        config.actualizado_en = datetime.now()

        guardada = self.repository.save(config)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "ACTUALIZAR_UMBRALES",
            f"Actualizados umbrales globales (RF-01.12): stock_bajo={guardada.umbral_stock_bajo_global}, "
            f"dias_caducidad={guardada.dias_alerta_caducidad}",
        )
        return guardada

    def generar_siguiente_secuencial(self, tipo: str) -> str:
        config = self.obtener_configuracion()
        tipo_norm = (tipo or "").strip().upper()

        if tipo_norm == "VENTA":
            actual = config.secuencial_venta
            config.secuencial_venta = actual + 1
            formateado = f"001-001-{actual:09d}"
        elif tipo_norm == "ORDEN_COMPRA":
            actual = config.secuencial_orden_compra
            config.secuencial_orden_compra = actual + 1
            formateado = f"OC-{actual:07d}"
        elif tipo_norm == "CIERRE_CAJA":
            actual = config.secuencial_cierre_caja
            config.secuencial_cierre_caja = actual + 1
            formateado = f"CC-{actual:07d}"
        else:
            raise BusinessException(
                f"Tipo de secuencial no válido: '{tipo}'. Valores permitidos: VENTA, ORDEN_COMPRA, CIERRE_CAJA",
                "tipo",
            )

        config.actualizado_en = datetime.now()
        self.repository.save(config)
        return formateado
