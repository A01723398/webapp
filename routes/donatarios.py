from flask import Blueprint, render_template, session, redirect, url_for, flash
from sqlalchemy.orm import joinedload

from database import get_session
from models import SatContribuyente, RegistroDonante, DocumentoArchivo, Transaccion, Alerta

donatarios_bp = Blueprint("donatarios", __name__, url_prefix="/donatarios")


@donatarios_bp.route("/<int:id_donante>")
def detalle_donatario(id_donante):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    sat_id_usuario = session.get("sat_id")
    is_admin = session.get("is_admin", False)

    with get_session() as db:
        donatario = (
            db.query(SatContribuyente)
            .filter(
                SatContribuyente.sat_id == id_donante,
                SatContribuyente.is_osc == False
            )
            .first()
        )

        if not donatario:
            flash("El donatario no existe.", "error")
            return redirect(url_for("dashboard.osc_dashboard"))

        if not is_admin:
            relacion = (
                db.query(RegistroDonante)
                .filter(
                    RegistroDonante.id_osc == sat_id_usuario,
                    RegistroDonante.id_donante == id_donante
                )
                .first()
            )
            if not relacion:
                flash("No tienes permiso para ver este donatario.", "error")
                return redirect(url_for("dashboard.osc_dashboard"))

        documentos = (
            db.query(DocumentoArchivo)
            .options(joinedload(DocumentoArchivo.tipo_documento))
            .filter(DocumentoArchivo.id_entidad == id_donante)
            .order_by(DocumentoArchivo.fecha_subida.desc())
            .all()
        )

        transacciones_query = (
            db.query(Transaccion)
            .options(
                joinedload(Transaccion.osc),
                joinedload(Transaccion.donante),
                joinedload(Transaccion.forma_pago),
            )
            .filter(Transaccion.id_donante == id_donante)
            .order_by(Transaccion.fecha.desc())
        )

        if not is_admin:
            transacciones_query = transacciones_query.filter(Transaccion.id_osc == sat_id_usuario)

        transacciones = transacciones_query.all()

        alertas_query = (
            db.query(Alerta)
            .options(joinedload(Alerta.transaccion))
            .filter(Alerta.id_donante == id_donante)
            .order_by(Alerta.created_at.desc())
        )

        if not is_admin:
            alertas_query = alertas_query.filter(Alerta.id_osc == sat_id_usuario)

        alertas = alertas_query.all()

    return render_template(
        "detalle_donatario.html",
        donatario=donatario,
        documentos=documentos,
        transacciones=transacciones,
        alertas=alertas,
        is_admin=is_admin,
    )