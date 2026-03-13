import re
from bs4 import BeautifulSoup


def extraer_campos_sat(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    data = {}

    for tr in soup.select("tbody tr"):
        tds = tr.find_all("td")
        if len(tds) >= 2:
            label = tds[0].get_text(" ", strip=True).rstrip(":")
            value = tds[1].get_text(" ", strip=True)
            if label and value is not None:
                data[label] = value

    msg = soup.get_text(" ", strip=True)
    m = re.search(r"El RFC:\s*([A-Z0-9]{12,13})", msg)
    if m:
        data["RFC"] = m.group(1)

    return data