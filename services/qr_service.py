from pathlib import Path
from uuid import uuid4

import cv2
import qrcode
from pyzbar.pyzbar import decode


def decode_qr_from_image(image_path: str) -> str | None:
    img = cv2.imread(image_path)
    if img is None:
        return None

    codes = decode(img)
    for code in codes:
        data = code.data.decode("utf-8").strip()
        if data:
            return data

    return None


def is_sat_qr_link(url: str) -> bool:
    if not url:
        return False

    texto = url.lower()
    return "sat.gob.mx" in texto


def generate_qr_image(qr_link: str, output_dir: str) -> str:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_Q,
        box_size=12,
        border=4,
    )
    qr.add_data(qr_link)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    file_name = f"qr_regenerado_{uuid4().hex}.png"
    full_path = output_path / file_name
    img.save(full_path)

    return str(full_path)