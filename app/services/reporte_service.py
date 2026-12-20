from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException
from app.repositories.reporte_repository import ReporteRepository
from app.schemas.reporte_schema import (
    CierreCajaReporteItem,
    InventarioReporteItem,
    MedioPagoResumen,
    RankingClienteItem,
    ReporteCierresResponse,
    ReporteInventarioResponse,
    ReporteVentasResponse,
    VentaReporteItem,
)

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _dinero(valor: Decimal | None) -> Decimal:
    if valor is None:
        return ZERO
    return Decimal(str(valor)).quantize(CENT, rounding=ROUND_HALF_UP)


class ReporteService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ReporteRepository(db)

    @staticmethod
    def _validar_rango(fecha_desde: date | None, fecha_hasta: date | None) -> None:
        if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
            raise BusinessException("fecha_desde no puede ser mayor que fecha_hasta", "fecha_desde")

    def reporte_ventas(
        self,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
    ) -> ReporteVentasResponse:
        self._validar_rango(fecha_desde, fecha_hasta)
        ventas = self.repo.listar_ventas(fecha_desde, fecha_hasta)
        ids_venta = [v.id_venta for v in ventas]

        subtotal = sum((_dinero(v.subtotal) for v in ventas), ZERO)
        descuento = sum((_dinero(v.descuento) for v in ventas), ZERO)
        iva = sum((_dinero(v.iva_total) for v in ventas), ZERO)
        total = sum((_dinero(v.total) for v in ventas), ZERO)

        desglose = [
            MedioPagoResumen(
                medio_pago=medio,
                total_recaudado=_dinero(monto),
                cantidad_pagos=cant,
            )
            for medio, monto, cant in self.repo.resumen_medios_pago(ids_venta)
        ]

        items = [
            VentaReporteItem(
                id_venta=v.id_venta,
                num_ticket=v.num_ticket,
                id_turno=v.id_turno,
                id_cliente=v.id_cliente,
                subtotal=_dinero(v.subtotal),
                descuento=_dinero(v.descuento),
                iva_total=_dinero(v.iva_total),
                total=_dinero(v.total),
                fecha_hora=v.fecha_hora,
            )
            for v in ventas
        ]

        return ReporteVentasResponse(
            total_ventas=len(items),
            monto_subtotal=_dinero(subtotal),
            monto_descuento=_dinero(descuento),
            monto_iva=_dinero(iva),
            monto_total=_dinero(total),
            desglose_pagos=desglose,
            ventas=items,
        )

    def reporte_cierres(
        self,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
    ) -> ReporteCierresResponse:
        self._validar_rango(fecha_desde, fecha_hasta)
        turnos = self.repo.listar_cierres(fecha_desde, fecha_hasta)

        suma_esp = sum((_dinero(t.saldo_esperado) for t in turnos), ZERO)
        suma_dec = sum((_dinero(t.saldo_declarado) for t in turnos), ZERO)
        suma_dif = sum((_dinero(t.diferencia) for t in turnos), ZERO)

        cierres = [
            CierreCajaReporteItem(
                id_turno=t.id_turno,
                num_cierre=t.num_cierre,
                id_usuario=t.id_usuario,
                terminal_pos=t.terminal_pos,
                base_inicial=_dinero(t.base_inicial),
                saldo_esperado=_dinero(t.saldo_esperado),
                saldo_declarado=_dinero(t.saldo_declarado) if t.saldo_declarado is not None else None,
                diferencia=_dinero(t.diferencia) if t.diferencia is not None else None,
                tipo_resultado=t.tipo_resultado,
                fecha_apertura=t.fecha_apertura,
                fecha_cierre=t.fecha_cierre,
            )
            for t in turnos
        ]

        return ReporteCierresResponse(
            total_cierres=len(cierres),
            suma_esperado=_dinero(suma_esp),
            suma_declarado=_dinero(suma_dec),
            suma_diferencias=_dinero(suma_dif),
            cierres=cierres,
        )

    def reporte_ranking_clientes(
        self,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        limite: int = 10,
    ) -> list[RankingClienteItem]:
        self._validar_rango(fecha_desde, fecha_hasta)
        if limite <= 0 or limite > 100:
            raise BusinessException("El límite del ranking debe estar entre 1 y 100", "limite")

        filas = self.repo.obtener_ranking_clientes(fecha_desde, fecha_hasta, limite)
        return [
            RankingClienteItem(
                posicion=idx,
                id_cliente=id_cli,
                identificacion=ident,
                nombres=nom,
                cantidad_compras=compras,
                monto_total=_dinero(monto),
            )
            for idx, (id_cli, ident, nom, compras, monto) in enumerate(filas, start=1)
        ]

    def reporte_inventario(
        self,
        solo_bajo_stock: bool = False,
        umbral: int = 5,
    ) -> ReporteInventarioResponse:
        integrado, raw_items = self.repo.obtener_inventario(solo_bajo_stock=solo_bajo_stock, umbral=umbral)
        items = [
            InventarioReporteItem(
                id_producto=i["id_producto"],
                sku=i["sku"],
                nombre=i["nombre"],
                stock_actual=i["stock_actual"],
                pvp=_dinero(i["pvp"]),
                activo=i["activo"],
            )
            for i in raw_items
        ]
        bajos = sum(1 for i in items if i.stock_actual <= umbral)
        return ReporteInventarioResponse(
            modulo_integrado=integrado,
            total_productos=len(items),
            productos_bajo_stock=bajos,
            items=items,
        )

    def _construir_tabla_exportacion(
        self,
        tipo: str,
        fecha_desde: date | None,
        fecha_hasta: date | None,
    ) -> tuple[str, list[str], list[list[str]]]:
        tipo_norm = tipo.strip().lower()

        if tipo_norm == "ventas":
            rep = self.reporte_ventas(fecha_desde, fecha_hasta)
            headers = ["ID Venta", "Ticket", "Turno", "Cliente", "Subtotal", "Descuento", "IVA", "Total", "Fecha"]
            rows = [
                [
                    str(v.id_venta),
                    v.num_ticket,
                    str(v.id_turno),
                    str(v.id_cliente),
                    f"{v.subtotal:.2f}",
                    f"{v.descuento:.2f}",
                    f"{v.iva_total:.2f}",
                    f"{v.total:.2f}",
                    v.fecha_hora.strftime("%Y-%m-%d %H:%M") if v.fecha_hora else "",
                ]
                for v in rep.ventas
            ]
            rows.append([
                "TOTALES",
                f"{rep.total_ventas} ventas",
                "",
                "",
                f"{rep.monto_subtotal:.2f}",
                f"{rep.monto_descuento:.2f}",
                f"{rep.monto_iva:.2f}",
                f"{rep.monto_total:.2f}",
                "",
            ])
            return "Reporte de Ventas", headers, rows

        if tipo_norm == "cierres":
            rep_c = self.reporte_cierres(fecha_desde, fecha_hasta)
            headers = ["ID Turno", "Num Cierre", "Usuario", "Terminal", "Base", "Esperado", "Declarado", "Diferencia", "Resultado"]
            rows = [
                [
                    str(c.id_turno),
                    c.num_cierre or "",
                    str(c.id_usuario),
                    c.terminal_pos,
                    f"{c.base_inicial:.2f}",
                    f"{c.saldo_esperado:.2f}",
                    f"{c.saldo_declarado:.2f}" if c.saldo_declarado is not None else "0.00",
                    f"{c.diferencia:.2f}" if c.diferencia is not None else "0.00",
                    c.tipo_resultado or "",
                ]
                for c in rep_c.cierres
            ]
            return "Reporte de Cierres de Caja", headers, rows

        if tipo_norm == "clientes":
            ranking = self.reporte_ranking_clientes(fecha_desde, fecha_hasta, limite=50)
            headers = ["Posición", "ID Cliente", "Identificación", "Nombres", "Compras", "Monto Total"]
            rows = [
                [
                    str(r.posicion),
                    str(r.id_cliente),
                    r.identificacion,
                    r.nombres,
                    str(r.cantidad_compras),
                    f"{r.monto_total:.2f}",
                ]
                for r in ranking
            ]
            return "Ranking de Clientes Frecuentes", headers, rows

        if tipo_norm == "inventario":
            inv = self.reporte_inventario(solo_bajo_stock=False)
            headers = ["ID Producto", "SKU", "Nombre", "Stock Actual", "PVP", "Activo"]
            rows = [
                [
                    str(p.id_producto),
                    p.sku or "",
                    p.nombre,
                    str(p.stock_actual),
                    f"{p.pvp:.2f}",
                    "SI" if p.activo else "NO",
                ]
                for p in inv.items
            ]
            return "Reporte de Inventario", headers, rows

        raise BusinessException(
            "Tipo de reporte inválido. Use: ventas, cierres, clientes o inventario",
            "tipo",
        )

    def exportar(
        self,
        tipo: str,
        formato: str,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
    ) -> tuple[bytes, str, str]:
        titulo, headers, rows = self._construir_tabla_exportacion(tipo, fecha_desde, fecha_hasta)
        fmt = formato.strip().lower()

        if fmt in {"xlsx", "excel"}:
            contenido = self._generar_excel(titulo, headers, rows)
            return (
                contenido,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                f"reporte_{tipo.lower()}.xlsx",
            )

        if fmt == "pdf":
            contenido = self._generar_pdf(titulo, headers, rows)
            return (
                contenido,
                "application/pdf",
                f"reporte_{tipo.lower()}.pdf",
            )

        raise BusinessException("Formato de exportación inválido. Use: pdf o xlsx", "formato")

    @staticmethod
    def _generar_excel(titulo: str, headers: list[str], rows: list[list[str]]) -> bytes:
        wb = Workbook()
        ws = wb.active
        ws.title = titulo[:31]

        ws.append([titulo])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"])
        ws.append([])
        ws.append(headers)

        header_row_idx = 4
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=header_row_idx, column=col_idx)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center")

        for fila in rows:
            ws.append(fila)

        buffer = BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def _generar_pdf(titulo: str, headers: list[str], rows: list[list[str]]) -> bytes:
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        story = [
            Paragraph(titulo, styles["Title"]),
            Paragraph(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles["Normal"]),
            Spacer(1, 12),
        ]

        data = [headers] + (rows if rows else [["Sin registros"] + [""] * (len(headers) - 1)])
        tabla = Table(data, repeatRows=1)
        tabla.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.HexColor("#F2F4F8")]),
                ]
            )
        )
        story.append(tabla)
        doc.build(story)
        return buffer.getvalue()