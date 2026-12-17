import hashlib
import json
import os
from pathlib import Path
from bs4 import BeautifulSoup
import requests

URL = "https://akademi.diyanet.gov.tr/verification/c82abdff-4133-406c-ac06-b3f4f1c55d9c"
BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
STATE_FILE = Path("son_durum.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
}


def ders_tablosunu_al(url: str) -> dict[str, dict[str, str]]:
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    dersler: dict[str, dict[str, str]] = {}

    for tr in soup.find_all("tr"):
        hucreler = tr.find_all("td")
        if len(hucreler) >= 7:
            ders_adi = " ".join(hucreler[0].get_text(" ").split())
            if not ders_adi or "Ders Kodu" in ders_adi:
                continue

            donem_ici = " | ".join(
                s.strip() for s in hucreler[4].get_text("\n").splitlines() if s.strip()
            )
            notu = " ".join(hucreler[5].get_text(" ").split())
            durum = " ".join(hucreler[6].get_text(" ").split())

            dersler[ders_adi] = {
                "donem_ici": donem_ici,
                "notu": notu,
                "durum": durum,
            }

    return dersler


def hash_hesapla(veri: dict) -> str:
    ham = json.dumps(veri, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(ham.encode("utf-8")).hexdigest()


def telegram_gonder(mesaj: str) -> None:
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    resp = requests.post(api_url, json={"chat_id": CHAT_ID, "text": mesaj[:4000]}, timeout=15)
    resp.raise_for_status()


def main() -> None:
    guncel_dersler = ders_tablosunu_al(URL)
    if not guncel_dersler:
        return

    guncel_hash = hash_hesapla(guncel_dersler)

    if not STATE_FILE.exists():
        STATE_FILE.write_text(
            json.dumps({"hash": guncel_hash, "dersler": guncel_dersler}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        telegram_gonder(f"Diyanet Akademi not takibi başlatıldı ({len(guncel_dersler)} ders takip ediliyor).")
        return

    onceki = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    if guncel_hash != onceki.get("hash"):
        eski_dersler = onceki.get("dersler", {})
        degisiklikler = []

        for ders_adi, yeni_bilgi in guncel_dersler.items():
            eski_bilgi = eski_dersler.get(ders_adi)
            if eski_bilgi != yeni_bilgi:
                mesaj_satiri = (
                    f"📌 {ders_adi}\n"
                    f"• Notlar: {yeni_bilgi['donem_ici'] or '-'}\n"
                    f"• Ortalama: {yeni_bilgi['notu'] or '-'} | Durum: {yeni_bilgi['durum'] or '-'}"
                )
                degisiklikler.append(mesaj_satiri)

        STATE_FILE.write_text(
            json.dumps({"hash": guncel_hash, "dersler": guncel_dersler}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        if degisiklikler:
            govde = "\n\n".join(degisiklikler)
            telegram_gonder(f"🔔 Yeni Not Açıklandı / Güncellendi!\n\n{govde}\n\nLink: {URL}")


if __name__ == "__main__":
    main()
