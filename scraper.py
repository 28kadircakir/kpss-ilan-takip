import os
import re
import json
import datetime
import urllib.request
from urllib.parse import urljoin
from bs4 import BeautifulSoup

APPS_SCRIPT_URL = os.environ.get("APPS_SCRIPT_URL", "")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def fetch_html(url, encoding="utf-8"):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode(encoding, errors="ignore")

def parse_tr_date(text):
    m = re.search(r"(\d{2})[./-](\d{2})[./-](\d{4})", text)
    if not m:
        return ""
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"

def scrape_kariyer_kapisi():
    base_url = "https://kariyerkapisi.gov.tr/isealim"
    items = []
    try:
        html = fetch_html(base_url, encoding="utf-8")
        soup = BeautifulSoup(html, "html.parser")
        links = soup.select("a[href]")
        print(f"Kariyer Kapisi link sayisi: {len(links)}")
        for a in links:
            text = " ".join(a.get_text(" ", strip=True).split())
            href = a.get("href", "")
            if len(text) < 10:
                continue
            low = text.lower()
            if not any(k in low for k in ["alım", "personel", "memur", "işçi", "destek", "şoför", "lise", "ortaöğretim", "sözleşmeli", "ilan", "bilişim"]):
                continue
            puan_match = re.search(r"(\d{2}(?:[.,]\d{1,2})?)\s*puan", low)
            puan = float(puan_match.group(1).replace(",", ".")) if puan_match else ""
            son_tarih = parse_tr_date(text) or (datetime.date.today() + datetime.timedelta(days=10)).isoformat()
            items.append({
                "kurum": text[:90],
                "kadro": "Kamu Personeli İlanı",
                "kaynak": "Kariyer Kapısı",
                "puan": puan,
                "egitim": "Ortaöğretim",
                "cinsiyet": "Fark etmez",
                "min_yas": 18,
                "max_yas": 35,
                "belgeler": "yok",
                "son_tarih": son_tarih,
                "sehir": "Türkiye Geneli",
                "link": urljoin(base_url, href)
            })
    except Exception as e:
        print(f"Kariyer Kapisi hata: {e}")
    print(f"Kariyer Kapisi bulunan ilan: {len(items)}")
    return items

def post_to_sheets(items):
    print(f"Gonderilecek toplam ilan: {len(items)}")
    if not APPS_SCRIPT_URL:
        print("HATA: APPS_SCRIPT_URL bos!")
        return
    if not items:
        return
    data = json.dumps(items).encode("utf-8")
    req = urllib.request.Request(
        APPS_SCRIPT_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        print("Sheets yaniti:", resp.read().decode("utf-8", errors="ignore"))

def main():
    all_items = scrape_kariyer_kapisi()
    unique = {item["link"]: item for item in all_items}.values()
    post_to_sheets(list(unique))

if __name__ == "__main__":
    main()
