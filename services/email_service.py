"""
Email service — sends a CFDI PDF to the donor's email address.

Config is read from environment variables (set in .env):
  SMTP_SERVER      e.g. smtp.gmail.com
  SMTP_PORT        587 (STARTTLS) or 465 (SSL). Default: 587
  SMTP_USE_SSL     set to "1" to force SMTP_SSL on port 465
  SMTP_USER        sender address  e.g. notificaciones@mi-osc.org
  SMTP_PASSWORD    app password
  SMTP_FROM_NAME   display name    e.g. "Mi OSC – Donativos"
  SMTP_NO_VERIFY   set to "1" to skip SSL cert verification (local dev only)

Leave SMTP_USER blank to disable the feature entirely.
"""
from __future__ import annotations

import os
import smtplib
import ssl
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _cfg(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


def _build_ssl_ctx() -> ssl.SSLContext:
    if _cfg("SMTP_NO_VERIFY") == "1":
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    else:
        ctx = ssl.create_default_context()
    return ctx


def _build_message(
    from_addr: str,
    from_name: str,
    to_addr: str,
    nombre_destinatario: str,
    nombre_osc: str,
    folio: str,
    pdf_bytes: bytes,
) -> MIMEMultipart:
    msg = MIMEMultipart()
    msg["From"]    = f"{from_name} <{from_addr}>"
    msg["To"]      = to_addr
    msg["Subject"] = f"Comprobante de Donativo — Folio {folio[:8]}"

    body = (
        f"Estimado/a {nombre_destinatario},\n\n"
        f"Adjunto encontrará su Comprobante Fiscal Digital (CFDI) de donativo "
        f"emitido por {nombre_osc}.\n\n"
        f"Folio Fiscal: {folio}\n\n"
        f"Puede verificar la autenticidad de este comprobante en el portal del SAT:\n"
        f"https://verificacfdi.facturaelectronica.sat.gob.mx\n\n"
        f"Gracias por su generoso apoyo.\n\n"
        f"Atentamente,\n{nombre_osc}"
    )
    msg.attach(MIMEText(body, "plain", "utf-8"))

    part = MIMEBase("application", "pdf")
    part.set_payload(pdf_bytes)
    encoders.encode_base64(part)
    part.add_header(
        "Content-Disposition",
        f'attachment; filename="CFDI_{folio[:8]}.pdf"',
    )
    msg.attach(part)
    return msg


def enviar_cfdi(
    destinatario_email: str,
    nombre_destinatario: str,
    nombre_osc: str,
    folio: str,
    pdf_bytes: bytes,
) -> bool:
    """
    Send the CFDI PDF to the donor via email.
    Returns True on success, False if config is missing or any error occurs.
    Never raises — caller must wrap in try/except as a safety net.
    """
    smtp_server = _cfg("SMTP_SERVER")
    smtp_port   = int(_cfg("SMTP_PORT", "587"))
    smtp_user   = _cfg("SMTP_USER")
    smtp_pass   = _cfg("SMTP_PASSWORD")
    from_name   = _cfg("SMTP_FROM_NAME") or nombre_osc
    use_ssl     = _cfg("SMTP_USE_SSL") == "1"

    if not smtp_server or not smtp_user or not smtp_pass:
        return False
    if not destinatario_email:
        return False

    ctx = _build_ssl_ctx()
    msg = _build_message(
        smtp_user, from_name, destinatario_email,
        nombre_destinatario, nombre_osc, folio, pdf_bytes,
    )
    raw = msg.as_bytes()

    # local_hostname='localhost' prevents EHLO failures when the machine
    # hostname contains spaces (e.g. on ITESM campus networks).

    # ── Try 1: SMTP_SSL (port 465 style) ────────────────────────────────────
    if use_ssl or smtp_port == 465:
        with smtplib.SMTP_SSL(
            smtp_server, smtp_port,
            local_hostname="localhost", context=ctx, timeout=20,
        ) as s:
            s.login(smtp_user, smtp_pass)
            s.sendmail(smtp_user, destinatario_email, raw)
            return True

    # ── Try 2: STARTTLS (port 587 style) ────────────────────────────────────
    with smtplib.SMTP(smtp_server, smtp_port, local_hostname="localhost", timeout=20) as s:
        s.starttls(context=ctx)
        s.login(smtp_user, smtp_pass)
        s.sendmail(smtp_user, destinatario_email, raw)
        return True
