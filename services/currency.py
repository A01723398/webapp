from decimal import Decimal
import requests
from config import Config


def convert_to_mxn(amount: Decimal, currency: str):
    currency = currency.upper().strip()

    if currency == "MXN":
        return Decimal(amount), Decimal("1")

    response = requests.get(
        Config.FX_API_URL,
        params={"from": currency, "to": "MXN"},
        timeout=20,
    )
    response.raise_for_status()

    data = response.json()
    rate = Decimal(str(data["rates"]["MXN"]))
    amount_mxn = Decimal(amount) * rate
    return amount_mxn.quantize(Decimal("0.01")), rate