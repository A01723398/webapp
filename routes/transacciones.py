from datetime import datetime
from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from sqlalchemy import func, extract
from database import get_session
from models import SatContribuyente, RegistroDonante, Transaccion, DimFormaPago
from services.currency import convert_to_mxn
from services.uma import get_monto_uma_mensual_maximo
from services.alerts import create_alert
from services.telegram_service import (
    notify_admin_and_osc,
    format_uma_alert_admin_message,
    format_uma_alert_osc_message,
    format_transaction_registered_admin_message,
    format_transaction_registered_osc_message,
    format_uma_already_covered_admin_message,
    format_uma_already_covered_osc_message,
)
from config import Config
from services.cfdi_service import generar_cfdi_pdf
from services.email_service import enviar_cfdi

transacciones_bp = Blueprint("transacciones", __name__, url_prefix="/transacciones")


@transacciones_bp.route("/registrar", methods=["GET", "POST"])
@transacciones_bp.route("/registrar", methods=["GET", "POST"])
def registrar_transaccion():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    sat_id_osc = session.get("sat_id")
    if not sat_id_osc:
        return redirect(url_for("sat.registrar_osc"))

    with get_session() as db:
        donantes = (
            db.query(SatContribuyente)
            .join(RegistroDonante, RegistroDonante.id_donante == SatContribuyente.sat_id)
            .filter(RegistroDonante.id_osc == sat_id_osc)
            .order_by(SatContribuyente.razon_social.asc())
            .all()
        )
        formas_pago = db.query(DimFormaPago).order_by(DimFormaPago.descripcion.asc()).all()

        if request.method == "POST":
            id_donante = int(request.form.get("id_donante"))
            monto = Decimal(request.form.get("monto"))
            moneda = request.form.get("moneda", "MXN").upper().strip()
            id_forma_pago = request.form.get("id_forma_pago")
            concepto = request.form.get("concepto", "").strip()

            monto_mxn, tipo_cambio = convert_to_mxn(monto, moneda)

            tx = Transaccion(
                id_osc=sat_id_osc,
                id_donante=id_donante,
                fecha=datetime.now(),
                monto=monto,
                moneda=moneda,
                monto_mxn=monto_mxn,
                tipo_cambio=tipo_cambio,
                id_forma_pago=int(id_forma_pago) if id_forma_pago else None,
                concepto=concepto,
                created_by=session["user_id"],
            )
            db.add(tx)
            db.flush()

            osc_obj = db.query(SatContribuyente).filter(SatContribuyente.sat_id == sat_id_osc).first()
            donante_obj = db.query(SatContribuyente).filter(SatContribuyente.sat_id == id_donante).first()

            nombre_osc = osc_obj.razon_social if osc_obj else f"ID {sat_id_osc}"
            nombre_donante = donante_obj.razon_social if donante_obj else f"ID {id_donante}"

            current_year = datetime.now().year
            current_month = datetime.now().month

            total_mes = (
                db.query(func.coalesce(func.sum(Transaccion.monto_mxn), 0))
                .filter(
                    Transaccion.id_osc == sat_id_osc,
                    Transaccion.id_donante == id_donante,
                    extract("year", Transaccion.fecha) == current_year,
                    extract("month", Transaccion.fecha) == current_month,
                )
                .scalar()
            ) or Decimal("0")

            threshold = get_monto_uma_mensual_maximo()

            ine_link = f"{Config.APP_BASE_URL}/ine/subir/{tx.id_transaccion}"

            if Decimal(total_mes) > Decimal(threshold):
                tx.requiere_ine = True

                mensaje_alerta_db = (
                    f"Se excedió el monto mensual permitido por UMA para el donante {nombre_donante}. "
                    f"Total del mes: ${float(total_mes):,.2f} MXN. "
                    f"Umbral: ${float(threshold):,.2f} MXN. "
                    f"Se requiere solicitar INE."
                )

                create_alert(
                    db=db,
                    tipo_alerta="uma_excedida",
                    id_osc=sat_id_osc,
                    id_donante=id_donante,
                    id_transaccion=tx.id_transaccion,
                    mensaje=mensaje_alerta_db,
                    nivel="critical",
                )

                if tx.ine_cargado:
                    admin_message = format_uma_already_covered_admin_message(
                        nombre_osc=nombre_osc,
                        nombre_donante=nombre_donante,
                        total_mes=total_mes,
                        threshold=threshold,
                        id_transaccion=tx.id_transaccion,
                    )
                    osc_message = format_uma_already_covered_osc_message(
                        nombre_donante=nombre_donante,
                        id_transaccion=tx.id_transaccion,
                    )
                else:
                    admin_message = format_uma_alert_admin_message(
                        nombre_osc=nombre_osc,
                        nombre_donante=nombre_donante,
                        total_mes=total_mes,
                        threshold=threshold,
                        id_transaccion=tx.id_transaccion,
                        ine_cargado=tx.ine_cargado,
                        ine_link=ine_link,
                    )
                    osc_message = format_uma_alert_osc_message(
                        nombre_donante=nombre_donante,
                        total_mes=total_mes,
                        threshold=threshold,
                        id_transaccion=tx.id_transaccion,
                        ine_cargado=tx.ine_cargado,
                        ine_link=ine_link,
                    )

                notify_admin_and_osc(
                    db=db,
                    osc_sat_id=sat_id_osc,
                    admin_message=admin_message,
                    osc_message=osc_message,
                )

                flash("Transacción registrada. Se excedió el umbral UMA y se requiere INE.", "warning")
            else:
                admin_message = format_transaction_registered_admin_message(
                    nombre_osc=nombre_osc,
                    nombre_donante=nombre_donante,
                    monto_original=monto,
                    moneda=moneda,
                    monto_mxn=monto_mxn,
                    concepto=concepto,
                    id_transaccion=tx.id_transaccion,
                )
                osc_message = format_transaction_registered_osc_message(
                    nombre_donante=nombre_donante,
                    monto_mxn=monto_mxn,
                    concepto=concepto,
                    id_transaccion=tx.id_transaccion,
                )

                notify_admin_and_osc(
                    db=db,
                    osc_sat_id=sat_id_osc,
                    admin_message=admin_message,
                    osc_message=osc_message,
                )

                flash("Transacción registrada correctamente.", "success")

            # ── CFDI generation & email (best-effort, never blocks the flow) ──
            try:
                pdf = generar_cfdi_pdf(osc_obj, donante_obj, tx)
                if pdf and donante_obj and donante_obj.correo:
                    sent = enviar_cfdi(
                        destinatario_email=donante_obj.correo,
                        nombre_destinatario=donante_obj.razon_social or donante_obj.correo,
                        nombre_osc=nombre_osc,
                        folio=str(tx.id_transaccion),
                        pdf_bytes=pdf,
                    )
                    if sent:
                        flash(
                            f"Comprobante (CFDI) enviado a {donante_obj.correo}.",
                            "success",
                        )
            except Exception:
                pass  # silently ignore — transaction is already saved

            return redirect(url_for("dashboard.osc_dashboard"))

    return render_template(
        "registrar_transaccion.html",
        donantes=donantes,
        formas_pago=formas_pago,
    )