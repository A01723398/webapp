import requests
from config import Config
from models import Usuario


def enviar_telegram(token: str, chat_id: str, texto: str) -> dict:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": texto,
        "disable_web_page_preview": False,
    }
    r = requests.post(url, json=payload, timeout=20)
    r.raise_for_status()
    return r.json()


def send_telegram_message(chat_id: str, message: str) -> bool:
    token = Config.TELEGRAM_BOT_TOKEN
    if not token or not chat_id or not message:
        return False

    try:
        enviar_telegram(token, chat_id, message)
        return True
    except Exception:
        return False


def send_telegram_to_admin(message: str) -> bool:
    if not Config.APPLESEED_CHAT_ID:
        return False
    return send_telegram_message(str(Config.APPLESEED_CHAT_ID), message)


def send_telegram_to_osc_user(db, osc_sat_id: int, message: str) -> bool:
    osc_user = db.query(Usuario).filter(Usuario.sat_id == osc_sat_id).first()
    if not osc_user or not osc_user.telegram_id:
        return False
    return send_telegram_message(str(osc_user.telegram_id), message)


def notify_admin_and_osc(db, osc_sat_id: int, admin_message: str, osc_message: str) -> dict:
    admin_ok = send_telegram_to_admin(admin_message)
    osc_ok = send_telegram_to_osc_user(db, osc_sat_id, osc_message)
    return {
        "admin_sent": admin_ok,
        "osc_sent": osc_ok,
    }


def format_transaction_registered_admin_message(
    nombre_osc: str,
    nombre_donante: str,
    monto_original,
    moneda: str,
    monto_mxn,
    concepto: str | None,
    id_transaccion: int,
) -> str:
    concepto = concepto or "Sin concepto"
    return (
        "💸 Nueva transacción registrada\n\n"
        f"OSC: {nombre_osc}\n"
        f"Donatario: {nombre_donante}\n"
        f"Transacción ID: {id_transaccion}\n"
        f"Monto original: {float(monto_original):,.2f} {moneda}\n"
        f"Monto MXN: ${float(monto_mxn):,.2f}\n"
        f"Concepto: {concepto}\n\n"
        "Estado: registrada correctamente."
    )


def format_transaction_registered_osc_message(
    nombre_donante: str,
    monto_mxn,
    concepto: str | None,
    id_transaccion: int,
) -> str:
    concepto = concepto or "Sin concepto"
    return (
        "✅ Transacción registrada correctamente\n\n"
        f"Donatario: {nombre_donante}\n"
        f"Transacción ID: {id_transaccion}\n"
        f"Monto MXN: ${float(monto_mxn):,.2f}\n"
        f"Concepto: {concepto}"
    )


def format_uma_alert_admin_message(
    nombre_osc: str,
    nombre_donante: str,
    total_mes,
    threshold,
    id_transaccion: int,
    ine_cargado: bool,
    ine_link: str,
) -> str:
    estado_ine = "INE ya cargada" if ine_cargado else "INE pendiente"
    accion = f"Revisar expediente / cargar INE: {ine_link}" if not ine_cargado else "Revisar expediente y validar documento."

    return (
        "🚨 Alerta LFPIORPI / UMA excedida\n\n"
        f"OSC involucrada: {nombre_osc}\n"
        f"Donatario: {nombre_donante}\n"
        f"Transacción ID: {id_transaccion}\n"
        f"Total acumulado del mes: ${float(total_mes):,.2f} MXN\n"
        f"Umbral UMA: ${float(threshold):,.2f} MXN\n"
        f"Estado INE: {estado_ine}\n\n"
        f"Acción sugerida: {accion}"
    )


def format_uma_alert_osc_message(
    nombre_donante: str,
    total_mes,
    threshold,
    id_transaccion: int,
    ine_cargado: bool,
    ine_link: str,
) -> str:
    if ine_cargado:
        return (
            "⚠️ Alerta de cumplimiento detectada\n\n"
            f"Donatario: {nombre_donante}\n"
            f"Transacción ID: {id_transaccion}\n"
            f"Total acumulado del mes: ${float(total_mes):,.2f} MXN\n"
            f"Umbral UMA: ${float(threshold):,.2f} MXN\n\n"
            "La operación excede el umbral UMA, pero el sistema marca que la INE ya fue cargada. "
            "Revisa que el documento corresponda correctamente al donatario."
        )

    return (
        "⚠️ Acción requerida: cargar INE\n\n"
        f"Donatario: {nombre_donante}\n"
        f"Transacción ID: {id_transaccion}\n"
        f"Total acumulado del mes: ${float(total_mes):,.2f} MXN\n"
        f"Umbral UMA: ${float(threshold):,.2f} MXN\n\n"
        "Esta operación excede el umbral mensual permitido por UMA. "
        f"Debes cargar la INE del donatario aquí:\n{ine_link}"
    )


def format_uma_already_covered_admin_message(
    nombre_osc: str,
    nombre_donante: str,
    total_mes,
    threshold,
    id_transaccion: int,
) -> str:
    return (
        "ℹ️ Operación sobre umbral UMA con expediente previo\n\n"
        f"OSC: {nombre_osc}\n"
        f"Donatario: {nombre_donante}\n"
        f"Transacción ID: {id_transaccion}\n"
        f"Total acumulado del mes: ${float(total_mes):,.2f} MXN\n"
        f"Umbral UMA: ${float(threshold):,.2f} MXN\n\n"
        "El umbral fue excedido, pero la transacción ya se marcó con INE cargada."
    )


def format_uma_already_covered_osc_message(
    nombre_donante: str,
    id_transaccion: int,
) -> str:
    return (
        "ℹ️ Umbral UMA excedido con documento ya cargado\n\n"
        f"Donatario: {nombre_donante}\n"
        f"Transacción ID: {id_transaccion}\n\n"
        "La operación rebasa el umbral UMA, pero el sistema indica que la INE ya está cargada. "
        "Verifica que el expediente esté correcto."
    )