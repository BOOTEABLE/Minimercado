from decimal import Decimal
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.cliente import CONSUMIDOR_FINAL_IDENTIFICACION, Cliente
from app.repositories.cliente_repository import ClienteRepository
from app.schemas.cliente_schema import ClienteCreate, ClientePreferenciasResponse, ClienteUpdate
from app.services.auditoria_service import AuditoriaService
from app.utils.identificacion_validator import es_cedula_valida, es_ruc_valido


class ClienteService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ClienteRepository(db)
        self.auditoria = AuditoriaService(db)

    def _validar_identificacion(self, identificacion: str, es_cf: bool) -> str:
        limpia = identificacion.strip()
        if es_cf or limpia == CONSUMIDOR_FINAL_IDENTIFICACION:
            return CONSUMIDOR_FINAL_IDENTIFICACION
        if len(limpia) == 10 and es_cedula_valida(limpia):
            return limpia
        if len(limpia) == 13 and es_ruc_valido(limpia):
            return limpia
        raise BusinessException(
            "Identificación ecuatoriana inválida (cédula 10 dígitos o RUC 13 dígitos)",
            "identificacion",
        )

    def crear(self, payload: ClienteCreate, id_usuario: int | None) -> Cliente:
        ident = self._validar_identificacion(payload.identificacion, payload.consumidor_final)
        if self.repo.get_by_identificacion(ident):
            raise BusinessException("Ya existe un cliente con esa identificación", "identificacion")

        es_cf = ident == CONSUMIDOR_FINAL_IDENTIFICACION
        cliente = Cliente(
            identificacion=ident,
            nombres="CONSUMIDOR FINAL" if es_cf else payload.nombres.strip(),
            consumidor_final=es_cf,
        )
        guardado = self.repo.save(cliente)
        self.auditoria.registrar_evento(id_usuario, "CLIENTES", "CREAR_CLIENTE", f"id={guardado.id_cliente}")
        return guardado

    def obtener_o_crear_consumidor_final(self) -> Cliente:
        existente = self.repo.get_by_identificacion(CONSUMIDOR_FINAL_IDENTIFICACION)
        if existente:
            return existente
        cf = Cliente(
            identificacion=CONSUMIDOR_FINAL_IDENTIFICACION,
            nombres="CONSUMIDOR FINAL",
            consumidor_final=True,
        )
        return self.repo.save(cf)

    def obtener(self, id_cliente: int) -> Cliente:
        cliente = self.repo.get_by_id(id_cliente)
        if not cliente:
            raise ResourceNotFoundException(f"Cliente {id_cliente} no encontrado", "id_cliente")
        return cliente

    def listar(self, filtro: str | None = None) -> list[Cliente]:
        return self.repo.list_all(filtro)

    def actualizar(self, id_cliente: int, payload: ClienteUpdate, id_usuario: int | None) -> Cliente:
        cliente = self.obtener(id_cliente)
        if cliente.consumidor_final:
            raise BusinessException("No se puede editar Consumidor Final", "identificacion")

        ident = self._validar_identificacion(payload.identificacion, False)
        otro = self.repo.get_by_identificacion(ident)
        if otro and otro.id_cliente != id_cliente:
            raise BusinessException("La identificación ya pertenece a otro cliente", "identificacion")

        cliente.identificacion = ident
        cliente.nombres = payload.nombres.strip()
        actualizado = self.repo.save(cliente)
        self.auditoria.registrar_evento(id_usuario, "CLIENTES", "ACTUALIZAR_CLIENTE", f"id={id_cliente}")
        return actualizado

    def preferencias(self, id_cliente: int) -> ClientePreferenciasResponse:
        cliente = self.obtener(id_cliente)
        if cliente.consumidor_final:
            raise BusinessException("Consumidor Final no acumula historial ni preferencias", "id_cliente")

        inspector = inspect(self.db.get_bind())
        tablas_actuales = set(inspector.get_table_names())

        total_compras = 0
        monto_acumulado = Decimal("0.00")
        top_productos: list[str] = []

        if "ventas" in tablas_actuales:
            resumen = self.db.execute(
                text(
                    """
                    SELECT COUNT(id_venta) AS total_compras,
                           COALESCE(SUM(total), 0) AS monto_acumulado
                    FROM ventas
                    WHERE id_cliente = :id_cliente
                    """
                ),
                {"id_cliente": id_cliente},
            ).mappings().first()

            if resumen:
                total_compras = int(resumen["total_compras"] or 0)
                monto_acumulado = Decimal(str(resumen["monto_acumulado"] or 0))

        if {"ventas", "detalle_ventas", "productos"}.issubset(tablas_actuales):
            top_rows = self.db.execute(
                text(
                    """
                    SELECT p.nombre, SUM(dv.cantidad) AS total_cant
                    FROM detalle_ventas dv
                    JOIN ventas v ON v.id_venta = dv.id_venta
                    JOIN productos p ON p.id_producto = dv.id_producto
                    WHERE v.id_cliente = :id_cliente
                    GROUP BY p.id_producto, p.nombre
                    ORDER BY total_cant DESC
                    LIMIT 5
                    """
                ),
                {"id_cliente": id_cliente},
            ).fetchall()
            top_productos = [r[0] for r in top_rows]

        return ClientePreferenciasResponse(
            id_cliente=cliente.id_cliente,
            identificacion=cliente.identificacion,
            nombres=cliente.nombres,
            total_compras=total_compras,
            monto_acumulado=monto_acumulado,
            top_productos=top_productos,
        )