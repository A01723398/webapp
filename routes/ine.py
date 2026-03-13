from pathlib import Path
from uuid import uuid4

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from werkzeug.utils import secure_filename
from sqlalchemy.orm import joinedload

from database import get_session
from models import Transaccion, DocumentoArchivo, DimDocumento, SatContribuyente

ine_bp = Blueprint("ine", __name__, url_prefix="/ine")


def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_UPLOAD_EXTENSIONS"]


@ine_bp.route("/subir/<int:id_transaccion>", methods=["GET", "POST"])
def subir_ine(id_transaccion):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    sat_id_usuario = session.get("sat_id")
    is_admin = session.get("is_admin", False)

    with get_session() as db:
        transaccion = (
            db.query(Transaccion)
            .options(
                joinedload(Transaccion.donante),
                joinedload(Transaccion.osc),
            )
            .filter(Transaccion.id_transaccion == id_transaccion)
            .first()
        )

        if not transaccion:
            flash("La transacción no existe.", "error")
            return redirect(url_for("dashboard.osc_dashboard"))

        if not is_admin and transaccion.id_osc != sat_id_usuario:
            flash("No tienes permiso para modificar esta transacción.", "error")
            return redirect(url_for("dashboard.osc_dashboard"))

        if request.method == "POST":
            archivo = request.files.get("archivo_ine")

            if not archivo or archivo.filename == "":
                flash("Debes seleccionar un archivo.", "error")
                return render_template("subir_ine.html", transaccion=transaccion)

            if not allowed_file(archivo.filename):
                flash("Tipo de archivo no permitido.", "error")
                return render_template("subir_ine.html", transaccion=transaccion)

            upload_dir = Path(current_app.static_folder) / "uploads"
            upload_dir.mkdir(parents=True, exist_ok=True)

            original_name = secure_filename(archivo.filename)
            ext = Path(original_name).suffix.lower()
            unique_name = f"ine_{id_transaccion}_{uuid4().hex}{ext}"
            save_path = upload_dir / unique_name

            archivo.save(save_path)

            tipo_ine = db.query(DimDocumento).filter(DimDocumento.nombre_documento == "INE").first()
            if not tipo_ine:
                tipo_ine = DimDocumento(nombre_documento="INE")
                db.add(tipo_ine)
                db.flush()

            doc = DocumentoArchivo(
                id_entidad=transaccion.id_donante,
                id_documento=tipo_ine.id_documento,
                url_ubicacion=f"static/uploads/{unique_name}",
            )
            db.add(doc)

            transaccion.ine_cargado = True

            flash("INE cargada correctamente.", "success")

            if is_admin:
                return redirect(url_for("dashboard.admin_dashboard"))
            return redirect(url_for("dashboard.osc_dashboard"))

    return render_template("subir_ine.html", transaccion=transaccion)