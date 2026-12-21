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
    VentaPorCategoriaItem,
    VentaPorProductoItem,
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

    def reporte_ventas_por_producto(
        self,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        id_categoria: int | None = None,
    ) -> list[VentaPorProductoItem]:
        self._validar_rango(fecha_desde, fecha_hasta)
        filas = self.repo.ventas_por_producto(fecha_desde, fecha_hasta, id_categoria=id_categoria)
        return [
            VentaPorProductoItem(
                id_producto=f["id_producto"],
                sku=f["sku"],
                producto=f["producto"],
                id_categoria=f["id_categoria"],
                categoria=f["categoria"],
                unidades_vendidas=f["unidades_vendidas"],
                total_vendido=_dinero(f["total_vendido"]),
            )
            for f in filas
        ]

    def reporte_ventas_por_categoria(
        self,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
    ) -> list[VentaPorCategoriaItem]:
        self._validar_rango(fecha_desde, fecha_hasta)
        filas = self.repo.ventas_por_categoria(fecha_desde, fecha_hasta)
        return [
            VentaPorCategoriaItem(
                id_categoria=f["id_categoria"],
                categoria=f["categoria"],
                unidades_vendidas=f["unidades_vendidas"],
                total_vendido=_dinero(f["total_vendido"]),
            )
            for f in filas
        ]

    def reporte_ventas(
        self,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        id_categoria: int | None = None,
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

        por_producto = self.reporte_ventas_por_producto(fecha_desde, fecha_hasta, id_categoria=id_categoria)
        por_categoria = self.reporte_ventas_por_categoria(fecha_desde, fecha_hasta)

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
            por_producto=por_producto,
            por_categoria=por_categoria,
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
        id_categoria: int | None = None,
        solo_activos: bool = False,
    ) -> ReporteInventarioResponse:
        integrado, raw_items = self.repo.obtener_inventario(
            solo_bajo_stock=solo_bajo_stock,
            umbral=umbral,
            id_categoria=id_categoria,
            solo_activos=solo_activos,
        )
        items: list[InventarioReporteItem] = []
        for i in raw_items:
            stock = int(i["stock_actual"])
            minimo = int(i["stock_minimo"])
            costo = _dinero(i["precio_costo"])
            pvp = _dinero(i["pvp"])
            val_costo = _dinero(costo * Decimal(stock))
            val_pvp = _dinero(pvp * Decimal(stock))
            es_bajo = stock <= minimo if minimo > 0 else stock <= umbral

            items.append(
                InventarioReporteItem(
                    id_producto=i["id_producto"],
                    sku=i["sku"],
                    nombre=i["nombre"],
                    id_categoria=i["id_categoria"],
                    categoria=i["categoria"],
                    stock_actual=stock,
                    stock_minimo=minimo,
                    bajo_stock=es_bajo,
                    precio_costo=costo,
                    pvp=pvp,
                    valor_total_costo=val_costo,
                    valor_total_pvp=val_pvp,
                    activo=i["activo"],
                )
            )

        bajos = sum(1 for i in items if i.bajo_stock)
        total_unidades = sum(i.stock_actual for i in items)
        total_val_costo = _dinero(sum((i.valor_total_costo for i in items), ZERO))
        total_val_pvp = _dinero(sum((i.valor_total_pvp for i in items), ZERO))

        return ReporteInventarioResponse(
            modulo_integrado=integrado,
            total_productos=len(items),
            productos_bajo_stock=bajos,
            total_unidades=total_unidades,
            valorizado_total_costo=total_val_costo,
            valorizado_total_pvp=total_val_pvp,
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

        if tipo_norm in {"ventas-productos", "ventas_productos"}:
            por_prod = self.reporte_ventas_por_producto(fecha_desde, fecha_hasta)
            headers = ["ID Producto", "SKU", "Producto", "Categoría", "Unidades Vendidas", "Total Vendido"]
            rows = [
                [
                    str(p.id_producto),
                    p.sku,
                    p.producto,
                    p.categoria,
                    str(p.unidades_vendidas),
                    f"{p.total_vendido:.2f}",
                ]
                for p in por_prod
            ]
            tot_u = sum(p.unidades_vendidas for p in por_prod)
            tot_m = _dinero(sum((p.total_vendido for p in por_prod), ZERO))
            rows.append(["TOTALES", "", f"{len(por_prod)} productos", "", str(tot_u), f"{tot_m:.2f}"])
            return "Reporte de Ventas por Producto", headers, rows

        if tipo_norm in {"ventas-categorias", "ventas_categorias"}:
            por_cat = self.reporte_ventas_por_categoria(fecha_desde, fecha_hasta)
            headers = ["ID Categoría", "Categoría", "Unidades Vendidas", "Total Vendido"]
            rows = [
                [
                    str(c.id_categoria),
                    c.categoria,
                    str(c.unidades_vendidas),
                    f"{c.total_vendido:.2f}",
                ]
                for c in por_cat
            ]
            tot_u = sum(c.unidades_vendidas for c in por_cat)
            tot_m = _dinero(sum((c.total_vendido for c in por_cat), ZERO))
            rows.append(["TOTALES", f"{len(por_cat)} categorías", str(tot_u), f"{tot_m:.2f}"])
            return "Reporte de Ventas por Categoría", headers, rows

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
            headers = [
                "ID",
                "SKU",
                "Producto",
                "Categoría",
                "Stock",
                "Mínimo",
                "Costo Unit.",
                "PVP Unit.",
                "Valor Costo",
                "Valor PVP",
                "Activo",
            ]
            rows = [
                [
                    str(p.id_producto),
                    p.sku or "",
                    p.nombre,
                    p.categoria or "",
                    str(p.stock_actual),
                    str(p.stock_minimo),
                    f"{p.precio_costo:.2f}",
                    f"{p.pvp:.2f}",
                    f"{p.valor_total_costo:.2f}",
                    f"{p.valor_total_pvp:.2f}",
                    "SI" if p.activo else "NO",
                ]
                for p in inv.items
            ]
            rows.append([
                "TOTALES",
                "",
                f"{inv.total_productos} productos",
                "",
                str(inv.total_unidades),
                "",
                "",
                "",
                f"{inv.valorizado_total_costo:.2f}",
                f"{inv.valorizado_total_pvp:.2f}",
                "",
            ])
            return "Reporte de Inventario Valorizado", headers, rows

        raise BusinessException(
            "Tipo de reporte inválido. Use: ventas, ventas-productos, ventas-categorias, cierres, clientes o inventario",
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
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.HexColor("#F2F4F8")]),
                ]
            )
        )
        story.append(tabla)
        doc.build(story)
        return buffer.getvalue()