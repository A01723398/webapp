from decimal import Decimal
import requests
from config import Config


def get_monto_uma_mensual_maximo() -> Decimal:
    response = requests.get(Config.UMA_API_URL, timeout=20)
    response.raise_for_status()
    data = response.json()
    value = Decimal(str(data["data"][0]["value"]))
    return (value * Decimal("1605")).quantize(Decimal("0.01"))