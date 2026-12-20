from typing import Any, Protocol
from sqlalchemy.orm import Session


class InventarioPort(Protocol):
    def buscar_producto(self, *, codigo: str | None = None, sku: str | None = None, nombre: str | None = None) -> list[Any]: ...
    def obtener_producto(self, id_producto: int) -> Any | None: ...
    def descontar_stock(self, session: Session, id_producto: int, cantidad: int, id_usuario: int, motivo: str) -> None: ...


class CajaPort(Protocol):
    def obtener_turno_abierto(self, id_usuario: int) -> Any | None: ...


class ClientePort(Protocol):
    def obtener_o_consumidor_final(self, identificacion: str | None) -> Any: ...


class PagoPort(Protocol):
    def obtener_pagos_de_venta(self, id_venta: int) -> list[Any]: ...
