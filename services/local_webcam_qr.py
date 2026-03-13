import cv2
from pyzbar.pyzbar import decode


def scan_qr_and_return_link(camera_index: int = 0) -> str | None:
    cap = cv2.VideoCapture(camera_index)

    if not cap.isOpened():
        raise RuntimeError("No se pudo abrir la cámara")

    print("Escaneando QR... Presiona q para salir.")

    qr_link = None

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("No se pudo leer un frame de la cámara")
                break

            codes = decode(frame)

            for code in codes:
                qr_data = code.data.decode("utf-8").strip()
                print("QR detectado:", qr_data)

                if "sat.gob.mx" in qr_data.lower():
                    qr_link = qr_data
                    return qr_link

            cv2.imshow("Escaneando QR (q para salir)", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

    return qr_link