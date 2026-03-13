from pathlib import Path
from uuid import uuid4

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app

from services.qr_service import decode_qr_from_image, is_sat_qr_link, generate_qr_image
from services.local_webcam_qr import scan_qr_and_return_link
from services.sat_fetcher import fetch_sat_page_data
from services.sat_parser import extraer_campos_sat

qr_bp = Blueprint("qr", __name__, url_prefix="/qr")


def allowed_qr_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in {"png", "jpg", "jpeg"}


def procesar_link_qr(qr_link: str):
    evidencias_dir = Path(current_app.root_path) / "evidencias"
    evidencias_dir.mkdir(parents=True, exist_ok=True)

    qr_image_path = generate_qr_image(qr_link, str(evidencias_dir))
    sat_files = fetch_sat_page_data(qr_link, str(evidencias_dir))

    html_text = Path(sat_files["html_path"]).read_text(encoding="utf-8", errors="ignore")
    sat_data = extraer_campos_sat(html_text)

    session["qr_flow_data"] = {
        "qr_link": qr_link,
        "qr_image_path": qr_image_path,
        "html_path": sat_files["html_path"],
        "screenshot_path": sat_files["screenshot_path"],
        "sat_data": sat_data,
    }


def _destino_redirect(destino: str):
    """Redirect to the correct registration page after QR processing."""
    if destino == "osc":
        return redirect(url_for("sat.registrar_osc"))
    return redirect(url_for("sat.registrar_donante"))


@qr_bp.route("/procesar", methods=["GET", "POST"])
def procesar_qr():
    if request.method == "POST":
        modo = request.form.get("modo", "imagen")
        destino = request.form.get("destino", "donante")
        qr_link = None

        try:
            upload_dir = Path(current_app.root_path) / "uploads"
            upload_dir.mkdir(parents=True, exist_ok=True)

            if modo == "imagen":
                archivo = request.files.get("archivo_qr")

                if not archivo or archivo.filename == "":
                    flash("Debes subir una imagen con el QR.", "error")
                    return render_template("procesar_qr.html")

                if not allowed_qr_file(archivo.filename):
                    flash("Tipo de archivo no permitido.", "error")
                    return render_template("procesar_qr.html")

                ext = Path(archivo.filename).suffix.lower()
                file_name = f"qr_input_{uuid4().hex}{ext}"
                save_path = upload_dir / file_name
                archivo.save(save_path)

                qr_link = decode_qr_from_image(str(save_path))

            elif modo == "url":
                qr_link = request.form.get("qr_url", "").strip()

            elif modo == "webcam":
                qr_link = request.form.get("qr_url_webcam", "").strip()

            else:
                flash("Modo no válido.", "error")
                return render_template("procesar_qr.html")

            if not qr_link:
                flash("No se pudo leer el QR.", "error")
                return render_template("procesar_qr.html")

            if not is_sat_qr_link(qr_link):
                flash("El QR no corresponde a un enlace SAT válido.", "error")
                return render_template("procesar_qr.html")

            procesar_link_qr(qr_link)
            flash("QR procesado. Revisa y confirma los datos extraídos.", "success")
            return _destino_redirect(destino)

        except Exception as e:
            flash(f"Error al procesar el QR: {str(e)}", "error")

    return render_template("procesar_qr.html")


@qr_bp.route("/webcam-local", methods=["POST"])
def procesar_qr_webcam_local():
    destino = request.form.get("destino", "donante")
    try:
        qr_link = scan_qr_and_return_link()

        if not qr_link:
            flash("No se detectó un QR válido desde la webcam.", "error")
            return redirect(url_for("qr.procesar_qr"))

        if not is_sat_qr_link(qr_link):
            flash("El QR no corresponde a un enlace SAT válido.", "error")
            return redirect(url_for("qr.procesar_qr"))

        procesar_link_qr(qr_link)
        flash("QR procesado. Revisa y confirma los datos extraídos.", "success")
        return _destino_redirect(destino)

    except Exception as e:
        flash(f"Error al procesar el QR con webcam local: {str(e)}", "error")
        return redirect(url_for("qr.procesar_qr"))
