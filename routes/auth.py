from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_session
from models import Usuario

auth_bp = Blueprint("auth", __name__)

# Hardcoded admin credentials (no DB required)
_ADMIN_USERNAME = "admin"
_ADMIN_PASSWORD = "admin123"


@auth_bp.route("/", methods=["GET"])
def root():
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        # Hardcoded admin bypass — always works regardless of DB state
        if username == _ADMIN_USERNAME and password == _ADMIN_PASSWORD:
            session["user_id"] = 0
            session["sat_id"] = None
            session["is_admin"] = True
            session["username"] = _ADMIN_USERNAME
            return redirect(url_for("dashboard.admin_dashboard"))

        with get_session() as db:
            user = db.query(Usuario).filter(Usuario.username == username, Usuario.activo == True).first()

            if not user or not check_password_hash(user.password_hash, password):
                flash("Usuario o contraseña inválidos.", "error")
                return render_template("login.html")

            session["user_id"] = user.id_usuario
            session["sat_id"] = user.sat_id
            session["is_admin"] = user.is_admin
            session["username"] = user.username

            if user.is_admin:
                return redirect(url_for("dashboard.admin_dashboard"))
            return redirect(url_for("dashboard.osc_dashboard"))

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        telegram_id = request.form.get("telegram_id", "").strip() or None

        if not username or not password:
            flash("Username y password son obligatorios.", "error")
            return render_template("register.html")

        with get_session() as db:
            existing = db.query(Usuario).filter(Usuario.username == username).first()
            if existing:
                flash("El username ya existe.", "error")
                return render_template("register.html")

            user = Usuario(
                username=username,
                password_hash=generate_password_hash(password),
                telegram_id=telegram_id,
                is_admin=False,
                activo=True,
            )
            db.add(user)
            db.flush()

            session["pending_user_id"] = user.id_usuario
            session["pending_username"] = user.username

        flash("Cuenta creada. Ahora registra tu OSC.", "success")
        return redirect(url_for("sat.registrar_osc"))

    return render_template("register.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "success")
    return redirect(url_for("auth.login"))