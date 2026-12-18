from datetime import datetime
from decimal import Decimal
from sqlalchemy.orm import Session

from app.config.security import hash_password
from app.models.configuracion_general import ConfiguracionGeneral
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.repositories.configuracion_repository import ConfiguracionRepository
from app.repositories.rol_repository import RolRepository
from app.repositories.usuario_repository import UsuarioRepository


def _permisos(lectura: bool, creacion: bool, modificacion: bool, anulacion: bool) -> dict:
    return {
        "lectura": lectura,
        "creacion": creacion,
        "modificacion": modificacion,
        "anulacion": anulacion,
    }


def _permisos_admin() -> dict:
    modulos = ["configuracion", "proveedores", "inventario", "ventas", "caja", "clientes", "reportes"]
    return {m: _permisos(True, True, True, True) for m in modulos}


def _permisos_cajero() -> dict:
    return {
        "configuracion": _permisos(False, False, False, False),
        "proveedores": _permisos(False, False, False, False),
        "inventario": _permisos(True, False, False, False),
        "ventas": _permisos(True, True, False, False),
        "caja": _permisos(True, True, True, False),
        "clientes": _permisos(True, True, True, False),
        "reportes": _permisos(True, False, False, False),
    }


def _permisos_bodeguero() -> dict:
    return {
        "configuracion": _permisos(False, False, False, False),
        "proveedores": _permisos(True, False, False, False),
        "inventario": _permisos(True, True, True, False),
        "ventas": _permisos(False, False, False, False),
        "caja": _permisos(False, False, False, False),
        "clientes": _permisos(False, False, False, False),
        "reportes": _permisos(True, False, False, False),
    }


def seed_initial_data(db: Session) -> None:
    """Inicializa los 3 roles mínimos (RF-01.01), el usuario admin/Admin2026 y la configuración general."""
    rol_repo = RolRepository(db)
    user_repo = UsuarioRepository(db)
    config_repo = ConfiguracionRepository(db)

    rol_admin = rol_repo.find_by_nombre_ignore_case("Administrador")
    if not rol_admin:
        rol_admin = rol_repo.save(Rol(nombre="Administrador", permisos_json=_permisos_admin(), activo=True))

    if not rol_repo.find_by_nombre_ignore_case("Cajero"):
        rol_repo.save(Rol(nombre="Cajero", permisos_json=_permisos_cajero(), activo=True))

    if not rol_repo.find_by_nombre_ignore_case("Bodeguero"):
        rol_repo.save(Rol(nombre="Bodeguero", permisos_json=_permisos_bodeguero(), activo=True))

    if not user_repo.find_by_username_ignore_case("admin"):
        user_repo.save(
            Usuario(
                id_rol=rol_admin.id_rol,
                cedula="1710034065",
                nombres_completos="Administrador General Minimercado",
                username="admin",
                password_hash=hash_password("Admin2026"),
                intentos_fallidos=0,
                bloqueado=False,
                estado=True,
            )
        )

    if not config_repo.find_first():
        config_repo.save(
            ConfiguracionGeneral(
                razon_social="MINIMERCADO GRUPO 03 S.A.",
                nombre_comercial="Minimercado Grupo 03",
                ruc="1790016919001",
                direccion="Av. 12 de Octubre y Patria, Quito - Ecuador",
                telefono="02-2555123",
                logo_url="https://minimercado.ups.edu.ec/logo.png",
                moneda="USD",
                decimales_moneda=2,
                iva_tarifa_general=Decimal("15.00"),
                iva_tarifa_cero=Decimal("0.00"),
                secuencial_venta=1,
                secuencial_orden_compra=1,
                secuencial_cierre_caja=1,
                ticket_encabezado="Bienvenido a Minimercado Grupo 03 — Calidad y ahorro diario",
                ticket_pie_pagina="Gracias por su compra. Conserve su ticket.",
                umbral_stock_bajo_global=10,
                dias_alerta_caducidad=15,
                actualizado_en=datetime.now(),
            )
        )
