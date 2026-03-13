from services.telegram_service import send_telegram_message
from config import Config


def main():
    if not Config.APPLESEED_CHAT_ID:
        print("Falta APPLESEED_CHAT_ID en configuración.")
        return

    ok = send_telegram_message(
        chat_id=str(Config.APPLESEED_CHAT_ID),
        message="✅ Mensaje de prueba desde la plataforma local OSC."
    )

    if ok:
        print("Mensaje enviado correctamente.")
    else:
        print("No se pudo enviar el mensaje.")


if __name__ == "__main__":
    main()