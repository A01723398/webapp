from flask import Blueprint, render_template

educacion_bp = Blueprint("educacion", __name__, url_prefix="/educacion")


@educacion_bp.route("/")
def modulos():
    return render_template("educacion.html")
