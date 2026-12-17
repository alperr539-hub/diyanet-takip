import hashlib
import json
import os
from pathlib import Path
from bs4 import BeautifulSoup
import requests

URL = "https://akademi.diyanet.gov.tr/verification/c82abdff-4133-406c-ac06-b3f4f1c55d9c"
BOT_TOKEN = os.environ["9202881182:AAGKHSdXktKb4yLEYRZgT6IePVZq4aw48qM"]
CHAT_ID = os.environ["8168039493"]
STATE_FILE = Path("son_durum.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
}


def sayfa_metni_al(url: str) -> str:
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    satirlar = [line.strip() for line in soup.get_text("\n").splitlines() if line.strip()]
    return "\n".join(satirlar)


def hash_hesapla(metin: str) -> str:
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()


def telegram_gonder(mesaj: str) -> None:
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    resp = requests.post(api_url, json={"chat_id": CHAT_ID, "text": mesaj[:4000]}, timeout=15)
    resp.raise_for_status()


def main() -> None:
    metin = sayfa_metni_al(URL)
    guncel_hash = hash_hesapla(metin)

    if not STATE_FILE.exists():
        STATE_FILE.write_text(
            json.dumps({"hash": guncel_hash, "metin": metin}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        telegram_gonder("Diyanet Akademi not takibi başlatıldı (ilk kayıt alındı).")
        return

    onceki = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    if guncel_hash != onceki.get("hash"):
        STATE_FILE.write_text(
            json.dumps({"hash": guncel_hash, "metin": metin}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        telegram_gonder(f"Diyanet Akademi not sayfasında değişiklik algılandı!\n\nLink: {URL}")


if __name__ == "__main__":
    main()
