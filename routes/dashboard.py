from datetime import datetime, timedelta
from decimal import Decimal
from flask import Blueprint, render_template, session, redirect, url_for, request
from sqlalchemy import func
from database import get_session
from models import SatContribuyente, Transaccion, RegistroDonante, Alerta
from sqlalchemy.orm import joinedload

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


def _require_login():
    if "user_id" not in session:
        return False
    return True


@dashboard_bp.route("/admin")
def admin_dashboard():
    if not _require_login():
        return redirect(url_for("auth.login"))
    if not session.get("is_admin"):
        return redirect(url_for("dashboard.osc_dashboard"))

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    search = request.args.get("search", "").strip()

    today = datetime.now().date()
    month_start = today.replace(day=1)

    with get_session() as db:
        num_oscs = db.query(func.count(SatContribuyente.sat_id)).filter(SatContribuyente.is_osc == True).scalar() or 0
        num_donantes = db.query(func.count(SatContribuyente.sat_id)).filter(SatContribuyente.is_osc == False).scalar() or 0

        num_tx_today = db.query(func.count(Transaccion.id_transaccion)).filter(func.date(Transaccion.fecha) == today).scalar() or 0
        num_tx_month = db.query(func.count(Transaccion.id_transaccion)).filter(Transaccion.fecha >= month_start).scalar() or 0
        num_tx_total = db.query(func.count(Transaccion.id_transaccion)).scalar() or 0

        monto_today = db.query(func.coalesce(func.sum(Transaccion.monto_mxn), 0)).filter(func.date(Transaccion.fecha) == today).scalar() or Decimal("0")
        monto_month = db.query(func.coalesce(func.sum(Transaccion.monto_mxn), 0)).filter(Transaccion.fecha >= month_start).scalar() or Decimal("0")
        monto_total = db.query(func.coalesce(func.sum(Transaccion.monto_mxn), 0)).scalar() or Decimal("0")

        tx_query = (
            db.query(Transaccion)
            .options(
                joinedload(Transaccion.donante),
                joinedload(Transaccion.osc),
                joinedload(Transaccion.forma_pago),
            )
            .order_by(Transaccion.fecha.desc())
        )

        recientes = tx_query.limit(20).all()

        donor_summary = (
            db.query(
                SatContribuyente.razon_social,
                func.count(Transaccion.id_transaccion).label("num_transacciones"),
                func.coalesce(func.sum(Transaccion.monto_mxn), 0).label("monto_total"),
            )
            .join(Transaccion, Transaccion.id_donante == SatContribuyente.sat_id)
            .group_by(SatContribuyente.razon_social)
            .order_by(func.sum(Transaccion.monto_mxn).desc())
        )

        if search:
            donor_summary = donor_summary.filter(
                SatContribuyente.rfc.ilike(f"%{search}%") |
                SatContribuyente.razon_social.ilike(f"%{search}%")
            )

        donor_summary = donor_summary.limit(25).all()

        alertas = (
            db.query(Alerta)
            .order_by(Alerta.created_at.desc())
            .limit(10)
            .all()
        )

    return render_template(
        "admin_dashboard.html",
        num_oscs=num_oscs,
        num_donantes=num_donantes,
        num_tx_today=num_tx_today,
        num_tx_month=num_tx_month,
        num_tx_total=num_tx_total,
        monto_today=monto_today,
        monto_month=monto_month,
        monto_total=monto_total,
        recientes=recientes,
        donor_summary=donor_summary,
        alertas=alertas,
    )


@dashboard_bp.route("/osc")
def osc_dashboard():
    if not _require_login():
        return redirect(url_for("auth.login"))

    sat_id = session.get("sat_id")
    if not sat_id:
        return redirect(url_for("sat.registrar_osc"))

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    today = datetime.now().date()
    month_start = today.replace(day=1)

    with get_session() as db:
        osc = db.query(SatContribuyente).filter(SatContribuyente.sat_id == sat_id).first()

        num_donantes = db.query(func.count(RegistroDonante.id_registro)).filter(RegistroDonante.id_osc == sat_id).scalar() or 0
        num_tx = db.query(func.count(Transaccion.id_transaccion)).filter(Transaccion.id_osc == sat_id).scalar() or 0
        num_tx_month = db.query(func.count(Transaccion.id_transaccion)).filter(
            Transaccion.id_osc == sat_id,
            Transaccion.fecha >= month_start
        ).scalar() or 0
        monto_total = db.query(func.coalesce(func.sum(Transaccion.monto_mxn), 0)).filter(Transaccion.id_osc == sat_id).scalar() or Decimal("0")
        monto_mes = db.query(func.coalesce(func.sum(Transaccion.monto_mxn), 0)).filter(
            Transaccion.id_osc == sat_id,
            Transaccion.fecha >= month_start
        ).scalar() or Decimal("0")
        monto_promedio = (monto_total / num_tx) if num_tx > 0 else Decimal("0")

        tx_query = (
        db.query(Transaccion)
        .options(
            joinedload(Transaccion.donante),
            joinedload(Transaccion.osc),
            joinedload(Transaccion.forma_pago),
        )
        .filter(Transaccion.id_osc == sat_id)
        .order_by(Transaccion.fecha.desc())
        )

        if start_date:
            tx_query = tx_query.filter(func.date(Transaccion.fecha) >= start_date)
        if end_date:
            tx_query = tx_query.filter(func.date(Transaccion.fecha) <= end_date)

        recientes = tx_query.limit(10).all()

        alertas = (
            db.query(Alerta)
            .filter(Alerta.id_osc == sat_id)
            .order_by(Alerta.created_at.desc())
            .limit(10)
            .all()
        )

        donantes = (
            db.query(SatContribuyente)
            .join(RegistroDonante, RegistroDonante.id_donante == SatContribuyente.sat_id)
            .filter(RegistroDonante.id_osc == sat_id)
            .order_by(SatContribuyente.razon_social.asc())
            .all()
        )

    return render_template(
        "osc_dashboard.html",
        osc=osc,
        num_donantes=num_donantes,
        num_tx=num_tx,
        num_tx_month=num_tx_month,
        monto_total=monto_total,
        monto_mes=monto_mes,
        monto_promedio=monto_promedio,
        recientes=recientes,
        alertas=alertas,
        donantes=donantes,
    )