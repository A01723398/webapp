from pathlib import Path
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options


def fetch_sat_page_data(url: str, output_dir: str) -> dict:
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    html_path = out_dir / "sat_qr.html"
    screenshot_path = out_dir / "sat_qr_full.png"

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--window-size=1280,900")

    driver = webdriver.Chrome(options=opts)

    try:
        driver.get(url)
        time.sleep(3)

        # Capture full-page screenshot by resizing the window to the total page height
        total_height = driver.execute_script("return document.body.scrollHeight")
        if total_height and total_height > 900:
            driver.set_window_size(1280, total_height)
            time.sleep(0.5)

        driver.save_screenshot(str(screenshot_path))

        html = driver.page_source
        html_path.write_text(html, encoding="utf-8")

    finally:
        driver.quit()

    return {
        "html_path": str(html_path),
        "screenshot_path": str(screenshot_path),
    }