from flask import Flask
from decimal import Decimal
from config import Config
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.sat import sat_bp
from routes.transacciones import transacciones_bp
from routes.ine import ine_bp
from routes.donatarios import donatarios_bp
from routes.qr import qr_bp
from routes.educacion import educacion_bp
#from routes.documentos import documentos_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    def format_currency(value):
        if value is None:
            return "0.00"
        try:
            return f"{float(value):,.2f}"
        except (ValueError, TypeError):
            return "0.00"

    def format_number(value):
        if value is None:
            return "0"
        try:
            return f"{float(value):,.2f}"
        except (ValueError, TypeError):
            return str(value)

    app.jinja_env.filters["currency"] = format_currency
    app.jinja_env.filters["numberfmt"] = format_number

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(sat_bp)
    app.register_blueprint(transacciones_bp)
    app.register_blueprint(ine_bp)
    app.register_blueprint(donatarios_bp)
    app.register_blueprint(qr_bp)
    app.register_blueprint(educacion_bp)
    #app.register_blueprint(documentos_bp)

    return app

app = create_app()


if __name__ == "__main__":
    app.run(debug=True)