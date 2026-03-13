"""
CFDI-like donation receipt generator.
Produces a professional PDF that mirrors the SAT CFDI layout.
Requires: reportlab, qrcode
If either library is missing the function returns None and the caller should skip silently.
"""
from __future__ import annotations

import io
import uuid
from datetime import datetime

try:
    import qrcode
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        HRFlowable,
        Image,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
        Paragraph,
    )
    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False


# ── colour palette (mimics SAT portal) ───────────────────────────────────────
_BLUE      = colors.HexColor("#003087")
_BLUE_LITE = colors.HexColor("#E6EEF8")
_GREEN     = colors.HexColor("#006B3C")
_GREEN_LITE= colors.HexColor("#E6F4EE")
_GREY_HDR  = colors.HexColor("#444444")
_GREY_ROW  = colors.HexColor("#F5F5F5")
_GREY_BDR  = colors.HexColor("#CCCCCC")
_BLACK     = colors.HexColor("#111111")
_MUTED     = colors.HexColor("#555555")


def _style(name: str, **kw) -> "ParagraphStyle":
    return ParagraphStyle(name, **kw)


def generar_cfdi_pdf(osc, donante, transaccion) -> bytes | None:
    """
    Build a CFDI-style donation receipt.

    Parameters
    ----------
    osc          : SatContribuyente  (emitter)
    donante      : SatContribuyente  (receiver / donor)
    transaccion  : Transaccion

    Returns
    -------
    bytes : raw PDF  |  None if reportlab/qrcode is unavailable
    """
    if not _AVAILABLE:
        return None

    folio = str(uuid.uuid4()).upper()
    fecha = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    # ── QR code ──────────────────────────────────────────────────────────────
    monto_str = f"{float(transaccion.monto_mxn):.6f}"
    qr_url = (
        f"https://verificacfdi.facturaelectronica.sat.gob.mx/default.aspx"
        f"?id={folio}&re={osc.rfc}&rr={donante.rfc}&tt={monto_str}"
    )
    qr_buf = io.BytesIO()
    qrcode.make(qr_url).save(qr_buf, format="PNG")
    qr_buf.seek(0)

    # ── PDF setup ────────────────────────────────────────────────────────────
    pdf_buf = io.BytesIO()
    doc = SimpleDocTemplate(
        pdf_buf, pagesize=A4,
        rightMargin=14 * mm, leftMargin=14 * mm,
        topMargin=14 * mm,   bottomMargin=14 * mm,
    )
    W = A4[0] - 28 * mm  # usable width

    # ── paragraph styles ─────────────────────────────────────────────────────
    s_title   = _style("t",  fontSize=13, textColor=_BLUE,  fontName="Helvetica-Bold", alignment=TA_CENTER, spaceAfter=2)
    s_sub     = _style("s",  fontSize=7,  textColor=_MUTED, fontName="Helvetica",      alignment=TA_CENTER)
    s_sec     = _style("sc", fontSize=7,  textColor=colors.white, fontName="Helvetica-Bold")
    s_lbl     = _style("l",  fontSize=6,  textColor=_MUTED, fontName="Helvetica")
    s_val     = _style("v",  fontSize=8,  textColor=_BLACK, fontName="Helvetica-Bold")
    s_val_sm  = _style("vs", fontSize=7,  textColor=_BLACK, fontName="Helvetica-Bold")
    s_mono    = _style("m",  fontSize=6,  textColor=_MUTED, fontName="Courier")
    s_total   = _style("to", fontSize=12, textColor=_BLUE,  fontName="Helvetica-Bold", alignment=TA_RIGHT)
    s_foot    = _style("f",  fontSize=5.5,textColor=_MUTED, fontName="Helvetica",      alignment=TA_CENTER)
    s_folio   = _style("fo", fontSize=6,  textColor=_BLUE,  fontName="Courier-Bold")

    def section_header(text: str, bg=_BLUE) -> Table:
        t = Table([[Paragraph(text, s_sec)]], colWidths=[W])
        t.setStyle(TableStyle([
            ("BACKGROUND",     (0, 0), (-1, -1), bg),
            ("TOPPADDING",     (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING",  (0, 0), (-1, -1), 4),
            ("LEFTPADDING",    (0, 0), (-1, -1), 7),
        ]))
        return t

    def data_table(rows: list, col_widths: list, hdr_bg=_BLUE_LITE) -> Table:
        t = Table(rows, colWidths=col_widths)
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0),  hdr_bg),
            ("TOPPADDING",    (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING",   (0, 0), (-1, -1), 5),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 5),
            ("GRID",          (0, 0), (-1, -1), 0.3, _GREY_BDR),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return t

    # ── story ─────────────────────────────────────────────────────────────────
    story = []

    # Title
    story.append(Paragraph("COMPROBANTE DE DONATIVO", s_title))
    story.append(Paragraph("Complemento de Donatarias Autorizadas &nbsp;·&nbsp; Versión 4.0", s_sub))
    story.append(Spacer(1, 3 * mm))
    story.append(HRFlowable(width="100%", thickness=2, color=_BLUE))
    story.append(Spacer(1, 3 * mm))

    # Folio / Fecha / Lugar
    story.append(data_table(
        [
            [Paragraph("Folio Fiscal (UUID)", s_lbl),
             Paragraph("Fecha y Hora de Expedición", s_lbl),
             Paragraph("Lugar de Expedición (CP)", s_lbl)],
            [Paragraph(folio, s_folio),
             Paragraph(fecha, s_val_sm),
             Paragraph(osc.cp or "N/A", s_val_sm)],
        ],
        [W * 0.50, W * 0.30, W * 0.20],
    ))
    story.append(Spacer(1, 4 * mm))

    # Emisor
    story.append(section_header("EMISOR  —  ORGANIZACIÓN DONATARIA AUTORIZADA", _BLUE))
    story.append(data_table(
        [
            [Paragraph("RFC", s_lbl),
             Paragraph("Denominación / Razón Social", s_lbl),
             Paragraph("Régimen Fiscal", s_lbl)],
            [Paragraph(osc.rfc or "—", s_val),
             Paragraph(osc.razon_social or "—", s_val_sm),
             Paragraph(osc.regimen or "601 – General de Ley", s_val_sm)],
        ],
        [W * 0.22, W * 0.52, W * 0.26],
    ))
    story.append(Spacer(1, 3 * mm))

    # Receptor
    story.append(section_header("RECEPTOR  —  DONANTE / CONTRIBUYENTE", _GREEN))
    story.append(data_table(
        [
            [Paragraph("RFC", s_lbl),
             Paragraph("Denominación / Razón Social", s_lbl),
             Paragraph("Correo Electrónico", s_lbl)],
            [Paragraph(donante.rfc or "—", s_val),
             Paragraph(donante.razon_social or "—", s_val_sm),
             Paragraph(donante.correo or "—", s_val_sm)],
        ],
        [W * 0.22, W * 0.46, W * 0.32],
        hdr_bg=_GREEN_LITE,
    ))
    story.append(Spacer(1, 3 * mm))

    # Concepto
    concepto_text  = transaccion.concepto or "Donativo en efectivo"
    forma_pago_txt = (
        transaccion.forma_pago.descripcion if transaccion.forma_pago else "No especificada"
    )
    story.append(section_header("CONCEPTO", _GREY_HDR))
    story.append(data_table(
        [
            [Paragraph("Descripción", s_lbl),
             Paragraph("Forma de Pago", s_lbl),
             Paragraph("Moneda", s_lbl),
             Paragraph("Monto Original", s_lbl),
             Paragraph("Tipo de Cambio", s_lbl)],
            [Paragraph(concepto_text, s_val_sm),
             Paragraph(forma_pago_txt, s_val_sm),
             Paragraph(transaccion.moneda or "MXN", s_val_sm),
             Paragraph(f"{float(transaccion.monto):,.2f}", s_val_sm),
             Paragraph(f"{float(transaccion.tipo_cambio or 1):,.4f}", s_val_sm)],
        ],
        [W * 0.34, W * 0.26, W * 0.10, W * 0.16, W * 0.14],
        hdr_bg=_GREY_ROW,
    ))
    story.append(Spacer(1, 2 * mm))

    # Total row
    total_tbl = Table(
        [["", Paragraph(f"TOTAL: &nbsp; ${float(transaccion.monto_mxn):,.2f} MXN", s_total)]],
        colWidths=[W * 0.60, W * 0.40],
    )
    total_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (1, 0), (1, 0), _BLUE_LITE),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (1, 0), (1, 0), 8),
        ("BOX",           (1, 0), (1, 0), 1, _BLUE),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(total_tbl)
    story.append(Spacer(1, 5 * mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=_GREY_BDR))
    story.append(Spacer(1, 3 * mm))

    # QR + sello block
    qr_img = Image(qr_buf, width=30 * mm, height=30 * mm)
    sello_note = (
        f"<b>Sello Digital del CFDI</b><br/><br/>"
        f"UUID: <font name='Courier'>{folio}</font><br/>"
        f"Fecha de timbrado: {fecha}<br/>"
        f"RFC Emisor: {osc.rfc or '—'} &nbsp;|&nbsp; RFC Receptor: {donante.rfc or '—'}<br/><br/>"
        f"Escanee el código QR para verificar este comprobante en el portal del SAT."
    )
    sello_tbl = Table(
        [[Paragraph("SELLO DIGITAL / VERIFICACIÓN", s_sec), ""],
         [Paragraph(sello_note, s_mono), qr_img]],
        colWidths=[W - 34 * mm, 34 * mm],
    )
    sello_tbl.setStyle(TableStyle([
        ("SPAN",           (0, 0), (1, 0)),
        ("BACKGROUND",     (0, 0), (1, 0), _GREY_HDR),
        ("BACKGROUND",     (0, 1), (0, 1), colors.HexColor("#FAFAFA")),
        ("TOPPADDING",     (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 4),
        ("LEFTPADDING",    (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",   (0, 0), (-1, -1), 6),
        ("VALIGN",         (0, 1), (0, 1), "TOP"),
        ("VALIGN",         (1, 1), (1, 1), "MIDDLE"),
        ("ALIGN",          (1, 1), (1, 1), "CENTER"),
        ("BOX",            (0, 0), (-1, -1), 0.5, _GREY_BDR),
    ]))
    story.append(sello_tbl)
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph(
        "Este documento es un Comprobante Fiscal Digital por Internet (CFDI) de tipo DONATIVO, "
        "generado por el sistema de cumplimiento OSC. "
        "Verifique su autenticidad en: verificacfdi.facturaelectronica.sat.gob.mx",
        s_foot,
    ))

    doc.build(story)
    pdf_buf.seek(0)
    return pdf_buf.read()
