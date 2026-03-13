from pathlib import Path
from uuid import uuid4

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    current_app,
)
from werkzeug.utils import secure_filename

from database import get_session
from models import (
    SatContribuyente,
    Usuario,
    RegistroDonante,
    DocumentoArchivo,
    DimDocumento,
    SituacionContribuyente,
    EntidadFederativa,
    Colonia,
    CP,
)

from datetime import datetime
from services.sat_parser import extraer_campos_sat
from services.alerts import create_alert
from services.telegram_service import send_telegram_message

sat_bp = Blueprint("sat", __name__, url_prefix="/sat")


def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_UPLOAD_EXTENSIONS"]


@sat_bp.route("/registrar-osc", methods=["GET", "POST"])
def registrar_osc():
    pending_user_id = session.get("pending_user_id")
    current_user_id = session.get("user_id")

    if not pending_user_id and not current_user_id:
        return redirect(url_for("auth.register"))

    qr_flow_data = session.get("qr_flow_data")
    prefill_data = qr_flow_data.get("sat_data", {}) if qr_flow_data else {}

    if request.method == "POST":
        modo = request.form.get("modo", "manual")

        try:
            with get_session() as db:
                sat_data = {}

                if modo == "manual":
                    sat_data = {
                    "RFC": request.form.get("rfc", "").strip().upper(),
                    "Denominación o Razón Social": request.form.get("razon_social", "").strip(),
                    "Correo electrónico": request.form.get("correo", "").strip(),

                    "Entidad Federativa": request.form.get("entidad", "").strip(),
                    "Municipio o delegación": request.form.get("municipio", "").strip(),
                    "Colonia": request.form.get("colonia", "").strip(),
                    "CP": request.form.get("cp", "").strip(),

                    "Tipo de vialidad": request.form.get("tipo_vialidad", "").strip(),
                    "Nombre de la vialidad": request.form.get("nombre_vialidad", "").strip(),
                    "Número exterior": request.form.get("numero_ext", "").strip(),
                    "Número interior": request.form.get("numero_int", "").strip(),

                    "Régimen": request.form.get("regimen", "").strip(),
                    "Régimen de capital": request.form.get("regimen_capital", "").strip(),
                    "Situación del contribuyente": request.form.get("situacion", "").strip(),

                    "Fecha de constitución": request.form.get("fecha_constitucion", "").strip(),
                    "Fecha de Inicio de operaciones": request.form.get("fecha_inicio_operaciones", "").strip(),
                    "Fecha del último cambio de situación": request.form.get("fecha_ultimo_cambio", "").strip(),
                    "Fecha de alta": request.form.get("fecha_alta", "").strip(),
                    }

                    contribuyente = _upsert_sat_contribuyente(db, sat_data, is_osc=True)
                    db.flush()

                elif modo == "upload_html":
                    archivo_html = request.files.get("archivo_html")
                    screenshot = request.files.get("archivo_screenshot")

                    if not archivo_html or archivo_html.filename == "":
                        flash("Debes subir el HTML del SAT.", "error")
                        return render_template("registrar_osc.html", prefill_data=prefill_data)

                    if not allowed_file(archivo_html.filename):
                        flash("Archivo HTML no permitido.", "error")
                        return render_template("registrar_osc.html", prefill_data=prefill_data)

                    html_text = archivo_html.read().decode("utf-8", errors="ignore")
                    sat_data = extraer_campos_sat(html_text)

                    contribuyente = _upsert_sat_contribuyente(db, sat_data, is_osc=True)
                    db.flush()

                    _save_uploaded_document(db, contribuyente.sat_id, "CONSTANCIA_FISCAL", archivo_html)

                    if screenshot and screenshot.filename:
                        _save_uploaded_document(db, contribuyente.sat_id, "QR_SAT", screenshot)

                elif modo == "qr_session":
                    if not qr_flow_data:
                        flash("No hay datos QR en sesión.", "error")
                        return render_template("registrar_osc.html", prefill_data={})

                    sat_data = qr_flow_data.get("sat_data", {})
                    contribuyente = _upsert_sat_contribuyente(db, sat_data, is_osc=True)
                    db.flush()

                    _save_local_generated_document(
                        db, contribuyente.sat_id, "QR_SAT", qr_flow_data.get("qr_image_path")
                    )
                    _save_local_generated_document(
                        db, contribuyente.sat_id, "CONSTANCIA_FISCAL", qr_flow_data.get("html_path")
                    )
                    _save_local_generated_document(
                        db, contribuyente.sat_id, "QR_SAT", qr_flow_data.get("screenshot_path")
                    )

                    session.pop("qr_flow_data", None)

                else:
                    flash("Modo de registro no válido.", "error")
                    return render_template("registrar_osc.html", prefill_data=prefill_data)

                user_id_to_link = pending_user_id or current_user_id
                if user_id_to_link:
                    _link_user_to_osc(db, user_id_to_link, contribuyente.sat_id)

                if pending_user_id:
                    _complete_login_session(db, contribuyente.sat_id, pending_user_id)

                flash("OSC registrada correctamente.", "success")
                return redirect(url_for("dashboard.osc_dashboard"))

        except ValueError as e:
            flash(str(e), "error")
        except Exception as e:
            flash(f"Error al registrar OSC: {str(e)}", "error")

    return render_template("registrar_osc.html", prefill_data=prefill_data)


@sat_bp.route("/registrar-donante", methods=["GET", "POST"])
def registrar_donante():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    sat_id_osc = session.get("sat_id")
    if not sat_id_osc:
        return redirect(url_for("sat.registrar_osc"))

    qr_flow_data = session.get("qr_flow_data")
    prefill_data = qr_flow_data.get("sat_data", {}) if qr_flow_data else {}

    if request.method == "POST":
        modo = request.form.get("modo", "manual")

        try:
            with get_session() as db:
                if modo == "manual":
                    sat_data = {
                        "RFC": request.form.get("rfc", "").strip().upper(),
                        "Denominación o Razón Social": request.form.get("razon_social", "").strip(),
                        "Correo electrónico": request.form.get("correo", "").strip(),
                    }

                    donante = _upsert_sat_contribuyente(db, sat_data, is_osc=False)
                    db.flush()

                elif modo == "upload_html":
                    archivo_html = request.files.get("archivo_html")
                    screenshot = request.files.get("archivo_screenshot")

                    if not archivo_html or archivo_html.filename == "":
                        flash("Debes subir el HTML del SAT.", "error")
                        return render_template("registrar_donante.html", prefill_data=prefill_data)

                    if not allowed_file(archivo_html.filename):
                        flash("Archivo HTML no permitido.", "error")
                        return render_template("registrar_donante.html", prefill_data=prefill_data)

                    html_text = archivo_html.read().decode("utf-8", errors="ignore")
                    sat_data = extraer_campos_sat(html_text)

                    donante = _upsert_sat_contribuyente(db, sat_data, is_osc=False)
                    db.flush()

                    _save_uploaded_document(db, donante.sat_id, "CONSTANCIA_FISCAL", archivo_html)

                    if screenshot and screenshot.filename:
                        _save_uploaded_document(db, donante.sat_id, "QR_SAT", screenshot)

                elif modo == "qr_session":
                    if not qr_flow_data:
                        flash("No hay datos QR en sesión.", "error")
                        return render_template("registrar_donante.html", prefill_data={})

                    # Use the user-edited form values (may differ from raw SAT data)
                    sat_data = {
                        "RFC": request.form.get("rfc", "").strip().upper(),
                        "Denominación o Razón Social": request.form.get("razon_social", "").strip(),
                        "Correo electrónico": request.form.get("correo", "").strip(),
                        "Entidad Federativa": request.form.get("entidad", "").strip(),
                        "Municipio o delegación": request.form.get("municipio", "").strip(),
                        "Colonia": request.form.get("colonia", "").strip(),
                        "CP": request.form.get("cp", "").strip(),
                        "Tipo de vialidad": request.form.get("tipo_vialidad", "").strip(),
                        "Nombre de la vialidad": request.form.get("nombre_vialidad", "").strip(),
                        "Número exterior": request.form.get("numero_ext", "").strip(),
                        "Número interior": request.form.get("numero_int", "").strip(),
                        "Régimen": request.form.get("regimen", "").strip(),
                        "Régimen de capital": request.form.get("regimen_capital", "").strip(),
                        "Situación del contribuyente": request.form.get("situacion", "").strip(),
                        "Fecha de constitución": request.form.get("fecha_constitucion", "").strip(),
                        "Fecha de Inicio de operaciones": request.form.get("fecha_inicio_operaciones", "").strip(),
                        "Fecha del último cambio de situación": request.form.get("fecha_ultimo_cambio", "").strip(),
                        "Fecha de alta": request.form.get("fecha_alta", "").strip(),
                    }
                    # Fill any blank field from the original SAT session data
                    for key, val in qr_flow_data.get("sat_data", {}).items():
                        if val and not sat_data.get(key):
                            sat_data[key] = val

                    donante = _upsert_sat_contribuyente(db, sat_data, is_osc=False)
                    db.flush()

                    _save_local_generated_document(
                        db, donante.sat_id, "QR_SAT", qr_flow_data.get("qr_image_path")
                    )
                    _save_local_generated_document(
                        db, donante.sat_id, "CONSTANCIA_FISCAL", qr_flow_data.get("html_path")
                    )
                    _save_local_generated_document(
                        db, donante.sat_id, "QR_SAT", qr_flow_data.get("screenshot_path")
                    )

                    session.pop("qr_flow_data", None)

                else:
                    flash("Modo de registro no válido.", "error")
                    return render_template("registrar_donante.html", prefill_data=prefill_data)

                existing_link = (
                    db.query(RegistroDonante)
                    .filter(
                        RegistroDonante.id_osc == sat_id_osc,
                        RegistroDonante.id_donante == donante.sat_id,
                    )
                    .first()
                )

                if not existing_link:
                    db.add(RegistroDonante(id_osc=sat_id_osc, id_donante=donante.sat_id))

                if donante.rfc and donante.rfc.endswith("XYZ"):
                    mensaje = f"RFC con posible coincidencia en base de riesgo: {donante.rfc}"
                    create_alert(db, "rfc_riesgo", sat_id_osc, donante.sat_id, None, mensaje, "critical")
                    try:
                        send_telegram_message(mensaje)
                    except Exception:
                        pass
                    flash("Donante registrado, pero se detectó una alerta de riesgo.", "warning")
                else:
                    flash("Donante registrado correctamente.", "success")

                return redirect(url_for("dashboard.osc_dashboard"))

        except ValueError as e:
            flash(str(e), "error")
        except Exception as e:
            flash(f"Error al registrar donante: {str(e)}", "error")

    return render_template("registrar_donante.html", prefill_data=prefill_data)


from datetime import datetime


def _parse_date(value: str | None):
    if not value:
        return None

    value = value.strip()
    if not value:
        return None

    for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def _get_or_create_situacion(db, nombre: str | None):
    if not nombre:
        return None

    nombre = nombre.strip()
    if not nombre:
        return None

    situacion = (
        db.query(SituacionContribuyente)
        .filter(SituacionContribuyente.nombre_situacion_contribuyente == nombre)
        .first()
    )
    if not situacion:
        situacion = SituacionContribuyente(nombre_situacion_contribuyente=nombre)
        db.add(situacion)
        db.flush()

    return situacion


def _get_or_create_colonia(db, nombre: str | None):
    if not nombre:
        return None

    nombre = nombre.strip()
    if not nombre:
        return None

    colonia = db.query(Colonia).filter(Colonia.nombre == nombre).first()
    if not colonia:
        colonia = Colonia(nombre=nombre)
        db.add(colonia)
        db.flush()

    return colonia


def _get_or_create_entidad(db, nombre: str | None):
    if not nombre:
        return None

    nombre = nombre.strip()
    if not nombre:
        return None

    entidad = db.query(EntidadFederativa).filter(EntidadFederativa.nombre == nombre).first()
    if not entidad:
        entidad = EntidadFederativa(nombre=nombre)
        db.add(entidad)
        db.flush()

    return entidad


def _get_or_create_cp(db, cp_value: str | None, entidad_nombre: str | None, colonia_nombre: str | None):
    if not cp_value:
        return None

    cp_value = cp_value.strip().zfill(5)
    if not cp_value:
        return None

    cp_obj = db.query(CP).filter(CP.cp == cp_value).first()
    if cp_obj:
        return cp_obj

    entidad = _get_or_create_entidad(db, entidad_nombre)
    colonia = _get_or_create_colonia(db, colonia_nombre)

    if not entidad or not colonia:
        return None

    cp_obj = CP(
        cp=cp_value,
        entidad_federativa_id=entidad.entidad_federativa_id,
        colonia_id=colonia.colonia_id,
    )
    db.add(cp_obj)
    db.flush()
    return cp_obj


def _upsert_sat_contribuyente(db, sat_data: dict, is_osc: bool) -> SatContribuyente:
    rfc = sat_data.get("RFC", "").strip().upper()
    razon_social = sat_data.get("Denominación o Razón Social", "").strip()
    correo = sat_data.get("Correo electrónico", "").strip() or None

    if not rfc or not razon_social:
        raise ValueError("No se pudo registrar: RFC y razón social son obligatorios.")

    situacion_nombre = sat_data.get("Situación del contribuyente")
    situacion = _get_or_create_situacion(db, situacion_nombre)

    cp_obj = _get_or_create_cp(
        db,
        sat_data.get("CP") or sat_data.get("Código Postal"),
        sat_data.get("Entidad Federativa"),
        sat_data.get("Colonia"),
    )

    values = {
        "is_osc": is_osc,
        "rfc": rfc,
        "razon_social": razon_social,
        "correo": correo,
        "fecha_constitucion": _parse_date(sat_data.get("Fecha de constitución")),
        "fecha_inicio_operaciones": _parse_date(sat_data.get("Fecha de Inicio de operaciones")),
        "fecha_ultimo_cambio_de_situacion": _parse_date(sat_data.get("Fecha del último cambio de situación")),
        "fecha_alta": _parse_date(sat_data.get("Fecha de alta")),
        "situacion_contribuyente_id": situacion.situacion_contribuyente_id if situacion else None,
        "cp": cp_obj.cp if cp_obj else None,
        "tipo_vialidad": sat_data.get("Tipo de vialidad"),
        "nombre_vialidad": sat_data.get("Nombre de la vialidad"),
        "numero_ext": sat_data.get("Número exterior"),
        "numero_int": sat_data.get("Número interior"),
        "regimen": sat_data.get("Régimen"),
        "regimen_capital": sat_data.get("Régimen de capital"),
    }

    existing = db.query(SatContribuyente).filter(SatContribuyente.rfc == rfc).first()

    if existing:
        for field, value in values.items():
            if value not in (None, ""):
                setattr(existing, field, value)
        return existing

    nuevo = SatContribuyente(**values)
    db.add(nuevo)
    return nuevo


def _link_user_to_osc(db, user_id: int, sat_id: int) -> None:
    user = db.query(Usuario).filter(Usuario.id_usuario == user_id).first()
    if user:
        user.sat_id = sat_id


def _complete_login_session(db, sat_id: int, user_id: int) -> None:
    user = db.query(Usuario).filter(Usuario.id_usuario == user_id).first()
    if not user:
        return

    session["user_id"] = user.id_usuario
    session["sat_id"] = sat_id
    session["is_admin"] = user.is_admin
    session["username"] = user.username
    session.pop("pending_user_id", None)
    session.pop("pending_username", None)


def _save_uploaded_document(db, sat_id: int, tipo_nombre: str, file_storage) -> None:
    upload_dir = Path(current_app.static_folder) / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    original_name = secure_filename(file_storage.filename)
    ext = Path(original_name).suffix.lower()
    unique_name = f"{uuid4().hex}{ext}"
    save_path = upload_dir / unique_name

    file_storage.stream.seek(0)
    file_storage.save(save_path)

    tipo = db.query(DimDocumento).filter(DimDocumento.nombre_documento == tipo_nombre).first()
    if not tipo:
        tipo = DimDocumento(nombre_documento=tipo_nombre)
        db.add(tipo)
        db.flush()

    doc = DocumentoArchivo(
        id_entidad=sat_id,
        id_documento=tipo.id_documento,
        url_ubicacion=f"static/uploads/{unique_name}",
    )
    db.add(doc)


def _save_local_generated_document(db, sat_id: int, tipo_nombre: str, local_path: str | None) -> None:
    if not local_path:
        return

    path_obj = Path(local_path)
    if not path_obj.exists():
        return

    tipo = db.query(DimDocumento).filter(DimDocumento.nombre_documento == tipo_nombre).first()
    if not tipo:
        tipo = DimDocumento(nombre_documento=tipo_nombre)
        db.add(tipo)
        db.flush()

    doc = DocumentoArchivo(
        id_entidad=sat_id,
        id_documento=tipo.id_documento,
        url_ubicacion=path_obj.as_posix(),
    )
    db.add(doc)